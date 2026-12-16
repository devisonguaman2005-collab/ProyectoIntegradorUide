# =============================================================================
#  REGLAS DEL JUEGO (game_logic.py)
#
#  Aquí está todo lo que pasa en una partida, sin dibujar nada: movimiento,
#  disparos del dragón, colisiones, vidas y quién gana. Lo usan el modo local
#  (game.py) y el servidor LAN (server.py), así las reglas son las mismas en
#  todos los modos. También tiene las funciones para empaquetar los mensajes
#  que viajan por la red.
#
#  Índice:
#    1. Constantes de la partida
#    2. Tamaños para las colisiones
#    3. Mensajes de red (JSON)
#    4. Crear y reiniciar una partida
#    5. Avanzar la partida (movimiento, disparos, golpes, fin)
#    6. Estado de la partida para dibujar o enviar
# =============================================================================
import json
import math
import os
import random

# -----------------------------------------------------------------------------
# 1. CONSTANTES DE LA PARTIDA
# -----------------------------------------------------------------------------
ANCHO, ALTO = 1200, 640  # tamaño de la ventana
VELOCIDAD_JUGADOR = 350  # píxeles por segundo
VELOCIDAD_BALA = 400  # píxeles por segundo
VIDAS = 3
DURACION_IFRAMES = 1.0  # segundos de invulnerabilidad después de un golpe
COOLDOWN_INICIAL = 5.0  # segundos entre la primera y la segunda ráfaga
COOLDOWN_MINIMO = 0.5  # lo más rápido que puede disparar el dragón
COOLDOWN_PASO = 0.5  # cuánto se acorta la espera después de cada ráfaga
ORIGEN_BALAS = (600, 300)  # de dónde salen los disparos (boca del dragón)
POS_DRAGON = (500, 200)  # esquina superior izquierda del dragón
MARGEN_SUPERIOR = 10  # el jugador no puede subir más arriba de esto
EMPATE = -1  # valor de "ganador" cuando los dos pierden a la vez


# -----------------------------------------------------------------------------
# 2. TAMAÑOS PARA LAS COLISIONES
# -----------------------------------------------------------------------------
# Tamaño (ancho, alto) en pantalla de cada cosa. Estos valores son de
# respaldo; cargar_tamanos los reemplaza por los tamaños reales de los sprites.
tamanos = {
    "personaje": (100, 100),
    "bala": (20, 20),
    "dragon": (200, 200),
}


# Lee los sprites para calcular su tamaño real ya escalado. Si pygame no está
# disponible o falta un archivo, se quedan los tamaños de respaldo.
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


# -----------------------------------------------------------------------------
# 3. MENSAJES DE RED
#    Cada mensaje es un diccionario convertido a texto JSON y terminado en un
#    salto de línea, así el que lo recibe sabe dónde termina cada uno.
# -----------------------------------------------------------------------------
# Convierte un diccionario en bytes listos para enviar por el socket.
def codificar(mensaje):
    texto = json.dumps(mensaje, separators=(",", ":")) + "\n"
    return texto.encode("utf-8")


# Convierte una línea de bytes recibida en un diccionario. Si llega algo
# que no es un mensaje válido devuelve None.
def decodificar(linea):
    try:
        mensaje = json.loads(linea.decode("utf-8"))
    except ValueError:
        return None
    if isinstance(mensaje, dict):
        return mensaje
    return None


# -----------------------------------------------------------------------------
# 4. CREAR Y REINICIAR UNA PARTIDA
# -----------------------------------------------------------------------------
# Devuelve las teclas de un jugador sin nada presionado.
def entrada_vacia():
    return {"up": False, "left": False, "down": False, "right": False}


# Crea una partida nueva para 1 o 2 jugadores.
def crear_partida(n_jugadores):
    partida = {"n": n_jugadores}
    reiniciar_partida(partida)
    return partida


# Pone una partida en su estado inicial: jugadores en su posición de salida
# con todas las vidas, sin balas, tiempo en cero y el dragón disparando lento.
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


# -----------------------------------------------------------------------------
# 5. AVANZAR LA PARTIDA
# -----------------------------------------------------------------------------
# True si dos rectángulos (x, y, ancho, alto) se tocan.
def chocan(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


# El dragón lanza "cantidad" balas desde su boca, cada una en una dirección
# al azar.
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


# Mueve a un jugador según sus teclas y el tiempo transcurrido, sin dejarlo
# salir de la pantalla.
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


# Avanza la partida "dt" segundos: mueve a los jugadores, hace disparar al
# dragón cuando toca, mueve las balas, revisa golpes (balas y tocar al
# dragón), quita vidas y revisa si la partida terminó.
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

    # Disparos: cada ráfaga trae entre 6 y 15 balas y la siguiente llega antes
    if partida["cooldown_actual"] <= 0:
        disparar(partida, 5 + random.randint(1, 10))
        partida["cooldown_actual"] = partida["cooldown_base"]
        partida["cooldown_base"] = max(
            COOLDOWN_MINIMO, partida["cooldown_base"] - COOLDOWN_PASO
        )
    else:
        partida["cooldown_actual"] -= dt

    # Balas: se mueven; desaparecen si chocan con un jugador o salen de la pantalla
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

    # Tocar al dragón también cuenta como golpe
    for i in range(len(jugadores)):
        j = jugadores[i]
        if chocan(j["x"], j["y"], pw, ph, POS_DRAGON[0], POS_DRAGON[1], dw, dh):
            golpes[i] = True

    # Un golpe quita una vida, salvo si el jugador sigue invulnerable
    for i in range(len(jugadores)):
        j = jugadores[i]
        if j["iframes"] > 0:
            j["iframes"] -= dt
        elif golpes[i]:
            j["vida"] = max(0, j["vida"] - 1)
            j["iframes"] = DURACION_IFRAMES

    revisar_fin(partida)


# Si algún jugador se quedó sin vidas, termina la partida. En partidas de 2
# guarda quién ganó (0 o 1) o EMPATE si los dos cayeron a la vez.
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


# -----------------------------------------------------------------------------
# 6. ESTADO DE LA PARTIDA
# -----------------------------------------------------------------------------
# Resume la partida en un diccionario pequeño (valores redondeados) con lo
# necesario para dibujarla: tiempo "t", jugadores "j" [x, y, vidas, iframes],
# balas "b" [x, y], si terminó "fin" y el ganador "g". Es lo que el servidor
# envía por la red y lo que usa game.py para dibujar.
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
