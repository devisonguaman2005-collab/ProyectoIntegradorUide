import json
import math
import os
import random

ANCHO, ALTO = 1200, 640
VELOCIDAD_JUGADOR = 350
VELOCIDAD_BALA = 400
VIDAS = 3
DURACION_IFRAMES = 1.0
COOLDOWN_INICIAL = 5.0
COOLDOWN_MINIMO = 0.5
COOLDOWN_PASO = 0.5
ORIGEN_BALAS = (600, 300)
POS_DRAGON = (500, 200)
MARGEN_SUPERIOR = 10
EMPATE = -1

tamanos = {
    "personaje": (100, 100),
    "bala": (20, 20),
    "dragon": (200, 200),
}


def cargar_tamanos(carpeta="sprites"):
    archivos = [
        ("personaje", "skin/player.png", 5),
        ("bala", "disparo.png", 2),
        ("dragon", "dragon.png", 7),
    ]
    try:
        import pygame

        for nombre, ruta, escala in archivos:
            imagen = pygame.image.load(os.path.join(carpeta, ruta))
            ancho, alto = imagen.get_size()
            tamanos[nombre] = (int(ancho * escala), int(alto * escala))
    except Exception:
        pass


def codificar(mensaje):
    texto = json.dumps(mensaje, separators=(",", ":")) + "\n"
    return texto.encode("utf-8")


def decodificar(linea):
    try:
        mensaje = json.loads(linea.decode("utf-8"))
    except ValueError:
        return None
    if isinstance(mensaje, dict):
        return mensaje
    return None


def chocan(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def entrada_vacia():
    return {"up": False, "left": False, "down": False, "right": False}


def crear_partida(n_jugadores):
    partida = {"n": n_jugadores}
    reiniciar_partida(partida)
    return partida


def reiniciar_partida(partida):
    # En solitario el jugador empieza en el mismo lugar que el Jugador 1 del VS
    if partida["n"] == 1:
        inicios = [(100, 280)]
    else:
        inicios = [(100, 280), (1020, 280)]
    jugadores = []
    for x, y in inicios:
        jugadores.append({"x": x, "y": y, "vida": VIDAS, "iframes": 0.0})
    partida["jugadores"] = jugadores
    partida["balas"] = []
    partida["tiempo"] = 0.0
    partida["cooldown_base"] = COOLDOWN_INICIAL
    partida["cooldown_actual"] = COOLDOWN_INICIAL
    partida["terminado"] = False
    partida["ganador"] = None


def disparar(partida, cantidad):
    for i in range(cantidad):
        angulo = math.radians(random.randint(0, 359))
        partida["balas"].append(
            {
                "x": float(ORIGEN_BALAS[0]),
                "y": float(ORIGEN_BALAS[1]),
                "dx": math.cos(angulo),
                "dy": math.sin(angulo),
            }
        )


def mover_jugador(jugador, entrada, dt):
    ancho, alto = tamanos["personaje"]
    paso = VELOCIDAD_JUGADOR * dt
    if entrada["up"]:
        jugador["y"] -= paso
    if entrada["down"]:
        jugador["y"] += paso
    if entrada["left"]:
        jugador["x"] -= paso
    if entrada["right"]:
        jugador["x"] += paso
    jugador["x"] = max(0, min(jugador["x"], ANCHO - ancho))
    jugador["y"] = max(MARGEN_SUPERIOR, min(jugador["y"], ALTO - alto))


def actualizar_partida(partida, dt, entradas):
    if partida["terminado"]:
        return
    partida["tiempo"] += dt
    pw, ph = tamanos["personaje"]
    bw, bh = tamanos["bala"]
    dw, dh = tamanos["dragon"]
    jugadores = partida["jugadores"]

    for i in range(len(jugadores)):
        mover_jugador(jugadores[i], entradas[i], dt)

    if partida["cooldown_actual"] <= 0:
        disparar(partida, 5 + random.randint(1, 10))
        partida["cooldown_actual"] = partida["cooldown_base"]
        partida["cooldown_base"] = max(
            COOLDOWN_MINIMO, partida["cooldown_base"] - COOLDOWN_PASO
        )
    else:
        partida["cooldown_actual"] -= dt

    golpes = [False] * len(jugadores)
    vivas = []
    for bala in partida["balas"]:
        bala["x"] += bala["dx"] * VELOCIDAD_BALA * dt
        bala["y"] += bala["dy"] * VELOCIDAD_BALA * dt
        choco = False
        for i in range(len(jugadores)):
            j = jugadores[i]
            if chocan(bala["x"], bala["y"], bw, bh, j["x"], j["y"], pw, ph):
                golpes[i] = True
                choco = True
        fuera = (
            bala["x"] < -20
            or bala["x"] > ANCHO + 20
            or bala["y"] < -20
            or bala["y"] > ALTO + 20
        )
        if not choco and not fuera:
            vivas.append(bala)
    partida["balas"] = vivas

    for i in range(len(jugadores)):
        j = jugadores[i]
        if chocan(j["x"], j["y"], pw, ph, POS_DRAGON[0], POS_DRAGON[1], dw, dh):
            golpes[i] = True

    for i in range(len(jugadores)):
        j = jugadores[i]
        if j["iframes"] > 0:
            j["iframes"] -= dt
        elif golpes[i]:
            j["vida"] = max(0, j["vida"] - 1)
            j["iframes"] = DURACION_IFRAMES

    revisar_fin(partida)


def revisar_fin(partida):
    muertos = []
    for j in partida["jugadores"]:
        muertos.append(j["vida"] <= 0)
    if True not in muertos:
        return
    partida["terminado"] = True
    if partida["n"] == 2:
        if muertos[0] and muertos[1]:
            partida["ganador"] = EMPATE
        elif muertos[0]:
            partida["ganador"] = 1
        else:
            partida["ganador"] = 0


def estado_partida(partida):
    jugadores = []
    for j in partida["jugadores"]:
        jugadores.append(
            [round(j["x"], 1), round(j["y"], 1), j["vida"], round(j["iframes"], 2)]
        )
    balas = []
    for b in partida["balas"]:
        balas.append([round(b["x"], 1), round(b["y"], 1)])
    return {
        "t": round(partida["tiempo"], 2),
        "j": jugadores,
        "b": balas,
        "fin": partida["terminado"],
        "g": partida["ganador"],
    }
