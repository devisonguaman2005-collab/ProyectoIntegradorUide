import socket

import game_logic

PUERTO = 5555

cli = {}


def reiniciar_cliente():
    cli["sock"] = None
    cli["buffer"] = b""
    cli["conexion"] = "desconectado"
    cli["error"] = ""
    cli["id"] = None
    cli["fase"] = "lobby"
    cli["cuenta"] = 0.0
    cli["estado"] = None
    cli["skins"] = None
    cli["conectados"] = 0
    cli["desconectado"] = False
    cli["ultima_entrada"] = None


reiniciar_cliente()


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


def marcar_desconexion():
    if cli["error"] == "":
        cli["desconectado"] = True


def conectar(ip, puerto, cara, color):
    reiniciar_cliente()
    try:
        sock = socket.create_connection((ip, puerto), timeout=3)
    except (OSError, ValueError, OverflowError):
        cli["error"] = f"No se pudo conectar a {ip}:{puerto}"
        return
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock.setblocking(False)
    cli["sock"] = sock
    cli["conexion"] = "conectando"
    enviar({"t": "hello", "cara": cara, "color": color})


def procesar_mensaje(mensaje):
    tipo = mensaje.get("t")
    if tipo == "bienvenida":
        cli["id"] = mensaje.get("id")
        cli["conexion"] = "conectado"
    elif tipo == "rechazo":
        cli["error"] = mensaje.get("motivo", "Conexión rechazada")
    elif tipo == "lobby":
        cli["conectados"] = mensaje.get("n", 0)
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


def actualizar_cliente():
    sock = cli["sock"]
    if sock is None:
        return
    try:
        datos = sock.recv(65536)
    except BlockingIOError:
        return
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


def enviar_input(up, left, down, right):
    entrada = (up, left, down, right)
    if cli["sock"] is None or entrada == cli["ultima_entrada"]:
        return
    cli["ultima_entrada"] = entrada
    enviar({"t": "input", "up": up, "left": left, "down": down, "right": right})


def pedir_revancha():
    enviar({"t": "revancha"})


def cerrar_cliente():
    sock = cli["sock"]
    if sock is not None:
        try:
            sock.close()
        except OSError:
            pass
    reiniciar_cliente()
