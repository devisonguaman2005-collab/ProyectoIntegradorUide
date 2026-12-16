# =============================================================================
#  CLIENTE LAN (client.py)
#
#  Lo usan los dos jugadores de una partida LAN (también el anfitrión, que se
#  conecta a su propio servidor). Envía al servidor la skin y las teclas del
#  jugador, y recibe el estado de la partida para que game.py lo dibuje.
#  El socket es no bloqueante: en cada frame se revisa si llegó algo y se sigue.
#
#  Índice:
#    1. Estado del cliente
#    2. Conectar y desconectar
#    3. Enviar mensajes al servidor
#    4. Recibir mensajes del servidor
# =============================================================================
import socket

import game_logic

# -----------------------------------------------------------------------------
# 1. ESTADO DEL CLIENTE
# -----------------------------------------------------------------------------
cli = {}


# Deja el cliente como recién abierto, sin conexión ni partida.
def reiniciar_cliente():
    cli["sock"] = None
    cli["buffer"] = b""  # bytes recibidos que aún no forman un mensaje completo
    cli["error"] = ""  # mensaje de error para mostrar (conexión rechazada, etc.)
    cli["id"] = None  # 0 = Jugador 1, 1 = Jugador 2
    cli["fase"] = "lobby"  # fase de la partida según el servidor
    cli["cuenta"] = 0.0  # segundos que faltan de la cuenta atrás
    cli["estado"] = None  # último estado de la partida recibido
    cli["skins"] = None  # [cara, color] de los dos jugadores
    cli["desconectado"] = False  # True si se perdió la conexión
    cli["ultima_entrada"] = None  # últimas teclas enviadas


reiniciar_cliente()


# -----------------------------------------------------------------------------
# 2. CONECTAR Y DESCONECTAR
# -----------------------------------------------------------------------------
# Se conecta al servidor en ip:puerto y le envía la skin del jugador. Si no
# puede conectarse (IP mala, nadie escuchando...) deja un mensaje de error.
def conectar(ip, puerto, cara, color):
    reiniciar_cliente()
    try:
        sock = socket.create_connection((ip, puerto), timeout=3)
    except (OSError, ValueError, OverflowError):
        cli["error"] = f"No se pudo conectar a {ip}:{puerto}"
        return
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # envío sin demora
    sock.setblocking(False)
    cli["sock"] = sock
    enviar({"t": "hello", "cara": cara, "color": color})


# Marca que se perdió la conexión (salvo que ya haya un error más concreto).
def marcar_desconexion():
    if cli["error"] == "":
        cli["desconectado"] = True


# Cierra la conexión y deja el cliente como nuevo.
def cerrar_cliente():
    sock = cli["sock"]
    if sock is not None:
        try:
            sock.close()
        except OSError:
            pass
    reiniciar_cliente()


# -----------------------------------------------------------------------------
# 3. ENVIAR MENSAJES AL SERVIDOR
# -----------------------------------------------------------------------------
# Envía un mensaje al servidor. Si la conexión se cayó, lo marca.
def enviar(mensaje):
    sock = cli["sock"]
    if sock is None:
        return
    try:
        sock.sendall(game_logic.codificar(mensaje))
    except BlockingIOError:
        pass
    except OSError:
        marcar_desconexion()


# Envía las teclas del jugador, pero solo cuando cambian, para no llenar la
# red con mensajes repetidos.
def enviar_input(up, left, down, right):
    entrada = (up, left, down, right)
    if cli["sock"] is None or entrada == cli["ultima_entrada"]:
        return
    cli["ultima_entrada"] = entrada
    enviar({"t": "input", "up": up, "left": left, "down": down, "right": right})


# Avisa al servidor que este jugador quiere la revancha.
def pedir_revancha():
    enviar({"t": "revancha"})


# -----------------------------------------------------------------------------
# 4. RECIBIR MENSAJES DEL SERVIDOR
# -----------------------------------------------------------------------------
# Lee lo que llegó del servidor (game.py lo llama en cada frame), lo separa
# en mensajes completos (uno por línea) y los procesa.
def actualizar_cliente():
    sock = cli["sock"]
    if sock is None:
        return
    try:
        datos = sock.recv(65536)
    except BlockingIOError:
        return  # no llegó nada todavía
    except OSError:
        marcar_desconexion()
        return
    if datos == b"":
        marcar_desconexion()
        return
    cli["buffer"] += datos
    while b"\n" in cli["buffer"]:
        linea, resto = cli["buffer"].split(b"\n", 1)
        cli["buffer"] = resto
        mensaje = game_logic.decodificar(linea)
        if mensaje:
            procesar_mensaje(mensaje)


# Actualiza el estado del cliente según el mensaje: "bienvenida" trae el id
# del jugador, "rechazo" un error, "inicio" las skins (empieza la cuenta),
# "e" el estado de la partida y "desconexion" que el rival se fue.
# Los mensajes "lobby" (cuántos hay conectados) se ignoran.
def procesar_mensaje(mensaje):
    tipo = mensaje.get("t")
    if tipo == "bienvenida":
        cli["id"] = mensaje.get("id")
    elif tipo == "rechazo":
        cli["error"] = mensaje.get("motivo", "Conexión rechazada")
    elif tipo == "inicio":
        cli["skins"] = mensaje.get("skins")
        cli["fase"] = "cuenta"
        cli["estado"] = None
    elif tipo == "e":
        cli["fase"] = mensaje.get("fase", cli["fase"])
        cli["cuenta"] = mensaje.get("cuenta", 0.0)
        cli["estado"] = mensaje.get("e")
    elif tipo == "desconexion":
        cli["desconectado"] = True
