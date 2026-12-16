# =============================================================================
#  SERVIDOR LAN (server.py)
#
#  Lo abre el jugador que pulsa "Crear partida". Acepta a los 2 jugadores,
#  recibe las teclas de cada uno, avanza la partida con las reglas de
#  game_logic.py y les envía el estado del juego 30 veces por segundo.
#  Usa sockets TCP no bloqueantes: en cada frame revisa si llegó algo y sigue,
#  así no hace falta usar hilos.
#
#  Normalmente corre dentro del juego (game.py lo llama en cada frame), pero
#  también se puede abrir solo con:  python server.py [puerto]
#
#  Índice:
#    1. Configuración y estado
#    2. Utilidades
#    3. Iniciar y detener el servidor
#    4. Enviar mensajes
#    5. Conexiones de los jugadores
#    6. Desarrollo de la partida
#    7. Bucle del servidor
# =============================================================================
import socket
import sys
import time

import game_logic

# -----------------------------------------------------------------------------
# 1. CONFIGURACIÓN Y ESTADO
# -----------------------------------------------------------------------------
PUERTO = 5555
ENVIO = 1 / 30  # cada cuánto se envía el estado a los jugadores (30 veces/s)
CUENTA_ATRAS = 3.0  # segundos de "3, 2, 1" antes de empezar

# Estado del servidor. Fases: "lobby" (esperando jugadores), "cuenta"
# (cuenta atrás), "jugando" y "fin" (esperando revancha).
srv = {"activo": False, "escucha": None}


# Pone el servidor como recién abierto: sin jugadores, en el lobby y sin
# partida.
def reiniciar_servidor():
    srv["clientes"] = {}  # id del jugador (0 o 1) -> su socket
    srv["buffers"] = {}  # bytes recibidos que aún no forman un mensaje completo
    srv["skins"] = {}  # id -> [cara, color]
    srv["listos"] = []  # jugadores que ya enviaron su skin
    srv["revancha"] = []  # jugadores que pidieron revancha
    srv["entradas"] = {0: game_logic.entrada_vacia(), 1: game_logic.entrada_vacia()}
    srv["fase"] = "lobby"
    srv["cuenta"] = 0.0
    srv["partida"] = None
    srv["acumulado"] = 0.0  # tiempo desde el último envío del estado


# -----------------------------------------------------------------------------
# 2. UTILIDADES
# -----------------------------------------------------------------------------
# Averigua la IP de este PC en la red local (la que debe escribir el otro
# jugador). "Conectar" un socket UDP no envía nada, solo elige la tarjeta de
# red; si no hay red devuelve 127.0.0.1.
def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    s.close()
    return ip


# Cierra un socket sin que un error al cerrarlo detenga el juego.
def cerrar_socket(sock):
    try:
        sock.close()
    except OSError:
        pass


# -----------------------------------------------------------------------------
# 3. INICIAR Y DETENER EL SERVIDOR
# -----------------------------------------------------------------------------
# Abre el puerto para que se conecten los jugadores. Si el puerto está
# ocupado lanza OSError (game.py lo atrapa y muestra un mensaje).
def iniciar_servidor(puerto=PUERTO):
    game_logic.cargar_tamanos()
    escucha = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    escucha.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        escucha.bind(("0.0.0.0", puerto))  # 0.0.0.0 = acepta desde cualquier red
        escucha.listen(2)
    except OSError:
        escucha.close()
        raise
    escucha.setblocking(False)
    srv["escucha"] = escucha
    reiniciar_servidor()
    srv["activo"] = True


# Desconecta a todos los jugadores y cierra el puerto.
def detener_servidor():
    if not srv["activo"]:
        return
    for cid in list(srv["clientes"]):
        cerrar_socket(srv["clientes"][cid])
    srv["clientes"] = {}
    cerrar_socket(srv["escucha"])
    srv["escucha"] = None
    srv["activo"] = False


# -----------------------------------------------------------------------------
# 4. ENVIAR MENSAJES
# -----------------------------------------------------------------------------
# Envía un mensaje a un jugador. Si su conexión falló, lo saca de la partida.
def enviar_a(cid, mensaje):
    sock = srv["clientes"].get(cid)
    if sock is None:
        return
    try:
        sock.sendall(game_logic.codificar(mensaje))
    except BlockingIOError:
        pass
    except OSError:
        quitar_cliente(cid)


# Envía el mismo mensaje a todos los jugadores conectados.
def difundir(mensaje):
    for cid in list(srv["clientes"]):
        enviar_a(cid, mensaje)


# Envía a todos el estado actual de la partida (posiciones, vidas, balas,
# fase y cuenta atrás).
def difundir_estado():
    if srv["partida"] is None:
        return
    difundir(
        {
            "t": "e",
            "fase": srv["fase"],
            "cuenta": round(max(0.0, srv["cuenta"]), 2),
            "e": game_logic.estado_partida(srv["partida"]),
        }
    )


# -----------------------------------------------------------------------------
# 5. CONEXIONES DE LOS JUGADORES
# -----------------------------------------------------------------------------
# Acepta a los jugadores que se están conectando y les da un id (0 o 1). Si
# ya hay 2 o la partida empezó, rechaza la conexión con un aviso.
def aceptar_clientes():
    while True:
        try:
            sock, _ = srv["escucha"].accept()
        except OSError:
            break  # no hay nadie más esperando
        sock.setblocking(False)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        libres = []
        for i in (0, 1):
            if i not in srv["clientes"]:
                libres.append(i)
        if len(libres) == 0 or srv["fase"] != "lobby":
            try:
                sock.sendall(
                    game_logic.codificar(
                        {"t": "rechazo", "motivo": "La partida ya está llena"}
                    )
                )
            except OSError:
                pass
            cerrar_socket(sock)
            continue
        cid = libres[0]
        srv["clientes"][cid] = sock
        srv["buffers"][cid] = b""
        enviar_a(cid, {"t": "bienvenida", "id": cid})
        difundir({"t": "lobby", "n": len(srv["clientes"])})


# Saca a un jugador desconectado. Si había una partida en curso, la cancela,
# vuelve al lobby y avisa al otro jugador.
def quitar_cliente(cid):
    if cid not in srv["clientes"]:
        return
    cerrar_socket(srv["clientes"][cid])
    del srv["clientes"][cid]
    del srv["buffers"][cid]
    srv["entradas"][cid] = game_logic.entrada_vacia()
    if cid in srv["revancha"]:
        srv["revancha"].remove(cid)
    if srv["fase"] != "lobby":
        srv["fase"] = "lobby"
        srv["partida"] = None
        srv["listos"] = []
        difundir({"t": "desconexion"})
    elif cid in srv["listos"]:
        srv["listos"].remove(cid)
    difundir({"t": "lobby", "n": len(srv["clientes"])})


# Lee lo que enviaron los jugadores, lo separa en mensajes completos (uno
# por línea) y los procesa. Si un jugador cerró la conexión, lo quita.
def leer_clientes():
    for cid in list(srv["clientes"]):
        sock = srv["clientes"].get(cid)
        if sock is None:
            continue
        try:
            datos = sock.recv(65536)
        except BlockingIOError:
            continue  # no llegó nada todavía
        except OSError:
            quitar_cliente(cid)
            continue
        if datos == b"":
            quitar_cliente(cid)
            continue
        srv["buffers"][cid] += datos
        while b"\n" in srv["buffers"][cid]:
            linea, resto = srv["buffers"][cid].split(b"\n", 1)
            srv["buffers"][cid] = resto
            mensaje = game_logic.decodificar(linea)
            if mensaje:
                procesar_mensaje(cid, mensaje)


# Atiende un mensaje de un jugador: "hello" trae su skin (y lo marca como
# listo), "input" sus teclas y "revancha" que quiere jugar otra vez.
def procesar_mensaje(cid, mensaje):
    tipo = mensaje.get("t")
    if tipo == "hello":
        try:
            srv["skins"][cid] = [
                int(mensaje.get("cara", 0)),
                int(mensaje.get("color", 0)),
            ]
        except (TypeError, ValueError):
            srv["skins"][cid] = [0, 0]
        if cid not in srv["listos"]:
            srv["listos"].append(cid)
    elif tipo == "input":
        entrada = game_logic.entrada_vacia()
        for tecla in entrada:
            entrada[tecla] = bool(mensaje.get(tecla))
        srv["entradas"][cid] = entrada
    elif tipo == "revancha":
        if srv["fase"] == "fin" and cid not in srv["revancha"]:
            srv["revancha"].append(cid)


# -----------------------------------------------------------------------------
# 6. DESARROLLO DE LA PARTIDA
# -----------------------------------------------------------------------------
# Crea (o reinicia, en una revancha) la partida, empieza la cuenta atrás y
# envía a los jugadores las skins de ambos.
def iniciar_partida():
    if srv["partida"] is None:
        srv["partida"] = game_logic.crear_partida(2)
    else:
        game_logic.reiniciar_partida(srv["partida"])
    srv["revancha"] = []
    srv["fase"] = "cuenta"
    srv["cuenta"] = CUENTA_ATRAS
    difundir(
        {
            "t": "inicio",
            "skins": [srv["skins"].get(0, [0, 0]), srv["skins"].get(1, [1, 2])],
        }
    )


# Hace avanzar la fase actual: en el lobby empieza cuando los 2 están listos,
# baja la cuenta atrás, juega la partida con las teclas recibidas y, al
# terminar, empieza la revancha cuando los 2 la pidieron.
def avanzar_partida(dt):
    fase = srv["fase"]
    if fase == "lobby":
        if len(srv["clientes"]) == 2 and 0 in srv["listos"] and 1 in srv["listos"]:
            iniciar_partida()
    elif fase == "cuenta":
        srv["cuenta"] -= dt
        if srv["cuenta"] <= 0:
            srv["fase"] = "jugando"
    elif fase == "jugando":
        entradas = [srv["entradas"][0], srv["entradas"][1]]
        game_logic.actualizar_partida(srv["partida"], dt, entradas)
        if srv["partida"]["terminado"]:
            srv["fase"] = "fin"
    elif fase == "fin":
        if 0 in srv["revancha"] and 1 in srv["revancha"]:
            iniciar_partida()


# -----------------------------------------------------------------------------
# 7. BUCLE DEL SERVIDOR
# -----------------------------------------------------------------------------
# Un paso del servidor (game.py lo llama en cada frame): acepta conexiones,
# lee mensajes, avanza la partida y cada 1/30 s envía el estado.
def actualizar_servidor(dt):
    if not srv["activo"]:
        return
    aceptar_clientes()
    leer_clientes()
    avanzar_partida(dt)
    srv["acumulado"] += dt
    if srv["acumulado"] >= ENVIO:
        srv["acumulado"] = 0.0
        difundir_estado()


# Ejecuta el servidor solo, sin ventana (python server.py [puerto]), hasta
# que se presiona Ctrl+C.
def main():
    puerto = PUERTO
    if len(sys.argv) > 1:
        puerto = int(sys.argv[1])
    iniciar_servidor(puerto)
    print(f"Servidor activo. Conectarse a {obtener_ip_local()}:{puerto}")
    print("Ctrl+C para detener.")
    previo = time.perf_counter()
    try:
        while True:
            ahora = time.perf_counter()
            dt = min(ahora - previo, 0.1)
            previo = ahora
            actualizar_servidor(dt)
            time.sleep(1 / 60)
    except KeyboardInterrupt:
        detener_servidor()


if __name__ == "__main__":
    main()
