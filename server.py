import socket
import sys
import time

import game_logic

PUERTO = 5555
ENVIO = 1 / 30
CUENTA_ATRAS = 3.0

srv = {"activo": False, "escucha": None}


def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    s.close()
    return ip


def reiniciar_servidor():
    srv["clientes"] = {}
    srv["buffers"] = {}
    srv["skins"] = {}
    srv["listos"] = []
    srv["revancha"] = []
    srv["entradas"] = {0: game_logic.entrada_vacia(), 1: game_logic.entrada_vacia()}
    srv["fase"] = "lobby"
    srv["cuenta"] = 0.0
    srv["partida"] = None
    srv["acumulado"] = 0.0


def cerrar_socket(sock):
    try:
        sock.close()
    except OSError:
        pass


def iniciar_servidor(puerto=PUERTO):
    game_logic.cargar_tamanos()
    escucha = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    escucha.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        escucha.bind(("0.0.0.0", puerto))
        escucha.listen(2)
    except OSError:
        escucha.close()
        raise
    escucha.setblocking(False)
    srv["escucha"] = escucha
    reiniciar_servidor()
    srv["activo"] = True


def detener_servidor():
    if not srv["activo"]:
        return
    for cid in list(srv["clientes"]):
        cerrar_socket(srv["clientes"][cid])
    srv["clientes"] = {}
    cerrar_socket(srv["escucha"])
    srv["escucha"] = None
    srv["activo"] = False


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


def difundir(mensaje):
    for cid in list(srv["clientes"]):
        enviar_a(cid, mensaje)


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


def aceptar_clientes():
    while True:
        try:
            sock, direccion = srv["escucha"].accept()
        except OSError:
            break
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


def leer_clientes():
    for cid in list(srv["clientes"]):
        sock = srv["clientes"].get(cid)
        if sock is None:
            continue
        try:
            datos = sock.recv(65536)
        except BlockingIOError:
            continue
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
