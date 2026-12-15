import math
import os

import pygame

import client
import escenas
import game_logic
import server
from game_logic import ALTO, ANCHO, EMPATE

pygame.init()

colores = escenas.colores
screen = pygame.display.set_mode((ANCHO, ALTO))
fuentetitulo = pygame.font.Font(None, 30)
fuenteabajo = pygame.font.Font(None, 20)
fuentegrande = pygame.font.Font(None, 70)
fuentemodos = pygame.font.Font(None, 50)  # titulo de la pantalla de modos
fuenteseleccion = pygame.font.Font(None, 42)  # titulo "Elijan sus personajes" (VS)
fuentedescripcion = pygame.font.Font(None, 28)  # textos al lado de los botones de modo


def cargar(ruta, convertir=True):
    imagen = pygame.image.load(ruta)
    if convertir:
        imagen = imagen.convert_alpha()
    return imagen


def cargar_opcional(ruta):
    try:
        return cargar(ruta)
    except (FileNotFoundError, pygame.error):
        return None


def escalar(imagen, escala):
    ancho = int(imagen.get_width() * escala)
    alto = int(imagen.get_height() * escala)
    return pygame.transform.scale(imagen, (ancho, alto))


player_base = cargar("sprites/skin/player.png")
skin_base = cargar("sprites/skin/skin.png")
# Cuadros de la caminata: 0 = normal, 1 = agachado (cabeza y torso 1 pixel mas abajo)
player_pasos = [cargar("sprites/skin/player1.png"), cargar("sprites/skin/player2.png")]
skin_pasos = [cargar("sprites/skin/skin1.png"), cargar("sprites/skin/skin2.png")]
FILA_PIERNAS = 12  # desde esta fila del sprite (16x16) empiezan las piernas
PASOS_POR_SEG = 10  # cuantas veces por segundo cambia de cuadro (siempre animado)
# Icono de la ventana: el primer cuadro del dragon (32x32)
icon = cargar("sprites/texturas nuevas/dragon1.png")
heart = cargar("sprites/heart.png")
emptyheart = cargar("sprites/empty_heart.png")
disparo = cargar("sprites/disparo.png")
dragon = cargar("sprites/dragon.png")
info = cargar("sprites/informacion.png")
configuracion = cargar("sprites/configuracion.png")
img_shop = cargar("sprites/shop.png", False)
img_play = cargar("sprites/play.png", False)
img_exit = cargar("sprites/exit.png", False)
img_menu = cargar("sprites/menu.png", False)
img_vs = cargar("sprites/vs.png", False)
# Titulo "ESQUIVA AL DRAGON" (pixel art de 116x33 con la paleta del dragon)
TITULO_ESCALA = 7  # tamano del titulo (7 = 812x231 px)
TITULO_Y = 30  # distancia del titulo al borde de arriba
BOTONES_Y = 290  # altura del primer boton del menu (los otros van 100 px mas abajo)
MODOS_Y = 280  # altura del primer boton en la pantalla de modos de juego
TIENDA_ESCALA = 20  # tamano del personaje en la tienda (20 = 320x320 px)
FLECHA_TIENDA_ANCHO = 15  # media base de las flechitas de la tienda (en el VS es 12)
FLECHA_TIENDA_LARGO = 20  # largo de las flechitas de la tienda (en el VS es 15)
SELECCION_ESCALA = 16  # tamano de los personajes al elegir skins en VS (16 = 256 px)
SELECCION_CENTRO_Y = 300  # altura del centro de los personajes en esa pantalla
FLECHA_VS_ANCHO = 15  # media base de las flechitas al elegir skins en VS
FLECHA_VS_LARGO = 20  # largo de las flechitas al elegir skins en VS
LAN_BOTON_ESCALA = (
    3  # tamano de los botones Crear partida / Unirse / Cancelar (3 = 219x48 px)
)
LAN_PERSONAJE_ESCALA = 18  # tamano del personaje en la pantalla LAN (18 = 288 px)
LAN_Y = 245  # altura del boton Crear partida (lo de abajo se mueve con el)
RESULTADO_ESCALA = 18  # tamano del personaje al terminar la partida (15 = 240 px)
TIENDA_CENTRO = (615, 335)  # centro del papel del pergamino en fondotienda
titulo = escalar(cargar("sprites/titulo.png"), TITULO_ESCALA)
img_single = cargar_opcional("sprites/singleplayer.png")
if img_single is None:
    img_single = img_play
img_lan = cargar("sprites/lan.png", False)
# Botones de la pantalla LAN (73x16, mismo estilo pixel art que play/shop/exit)
img_crear = cargar("sprites/crear.png", False)
img_unirse = cargar("sprites/unirse.png", False)
img_cancelar = cargar("sprites/cancelar.png", False)

total_caras = len([f for f in os.listdir("sprites/skin/caras") if f[:-4].isdigit()])

disparo = escalar(disparo, 2)
dragon = escalar(dragon, 7)


# ----- Fondos de pantalla -----
def fondo_pantalla(imagen, recortar_abajo=False):
    # Escala el sprite por un numero entero (asi los pixeles se ven parejos) hasta
    # cubrir toda la ventana. Si sobra imagen, recorta los lados y la parte de
    # arriba, o la de abajo si recortar_abajo es True.
    # Los fondos de 240x128 entran exactos (x5); fondoatras (128x88) se escala x10.
    escala = math.ceil(max(ANCHO / imagen.get_width(), ALTO / imagen.get_height()))
    grande = escalar(imagen, escala)
    resultado = pygame.Surface((ANCHO, ALTO))
    resultado.fill((0, 0, 0))  # por si el sprite tiene pixeles transparentes
    x = (ANCHO - grande.get_width()) // 2
    if recortar_abajo:
        y = 0
    else:
        y = ALTO - grande.get_height()
    resultado.blit(grande, (x, y))
    return resultado


def fondo_con_puerta(pared, atras):
    # "fondo" tiene una puerta en arco transparente: detras se pone "fondoatras"
    # (el tesoro), centrado y apoyado en el borde de abajo, para verlo por la puerta
    imagen = pygame.Surface(pared.get_size())
    imagen.fill((0, 0, 0))
    x = (pared.get_width() - atras.get_width()) // 2
    y = pared.get_height() - atras.get_height()
    imagen.blit(atras, (x, y))
    imagen.blit(pared, (0, 0))
    return imagen


fondo_dragon = fondo_pantalla(cargar("sprites/fondos/fondodragon.png"))
fondo_extras = fondo_pantalla(cargar("sprites/fondos/fondoextras.png"))
fondo_tienda = fondo_pantalla(cargar("sprites/fondos/fondotienda.png"))
# En la pantalla principal se deja ver el cielo negro de arriba (ahi va el titulo)
fondo_atras = fondo_pantalla(
    cargar("sprites/fondos/fondoatras.png"), recortar_abajo=True
)
fondo_modos = fondo_pantalla(
    fondo_con_puerta(
        cargar("sprites/fondos/fondo.png"), cargar("sprites/fondos/fondoatras.png")
    )
)
# Que fondo lleva cada escena. Las que no aparecen aqui siguen con fondo blanco.
FONDOS_POR_ESCENA = {
    "menu": fondo_atras,  # pantalla principal
    "modos": fondo_modos,  # seleccion de modo de juego
    "seleccion": fondo_modos,  # elegir skins en VS (mismo fondo que modos)
    "lan_menu": fondo_modos,  # pantalla LAN (mismo fondo que modos)
    "lan_espera": fondo_modos,  # esperando al otro jugador (crear/unirse a partida)
    "tienda": fondo_tienda,  # shop
    "juego": fondo_dragon,  # partida de 1 jugador y VS local
    "lan_juego": fondo_dragon,  # partida LAN
    "config": fondo_extras,  # pantalla de volumen
    "info": fondo_extras,  # pantalla de informacion
    "resultado": fondo_extras,  # fin de la partida (1 jugador, VS y LAN)
}

# ----- Animacion del dragon (solo visual: no cambia colisiones ni el modo LAN) -----
# Cuadros del dragon, se muestran en orden 1 -> 2 -> 3 -> 4 -> 1 ...
dragon_cuadros = []
for i in range(1, 5):
    dragon_cuadros.append(escalar(cargar(f"sprites/texturas nuevas/dragon{i}.png"), 7))
# Cuadros del aura (destello amarillo), cada aura los recorre 1 -> 2 -> 3 -> 1 ...
# Se guardan sin escalar porque el tamano cambia en cada frame (crece y se achica)
aura_cuadros = []
for i in range(1, 4):
    aura_cuadros.append(cargar(f"sprites/texturas nuevas/auradragon{i}.png"))
CUADROS_POR_SEG_DRAGON = 5  # velocidad del aleteo
CUADROS_POR_SEG_AURA = 10  # velocidad del destello
CANTIDAD_AURAS = 2  # auras apiladas detras del dragon
VUELTAS_POR_SEG_AURA = 0.25  # giro sobre su eje: una vuelta cada 4 segundos
ESCALA_AURA_MIN = 15  # tamano mas pequeno (veces el sprite original)
ESCALA_AURA_MAX = 25  # tamano mas grande
PULSOS_POR_SEG_AURA = 0.50  # crece y se achica una vez cada 2 segundos
heart = escalar(heart, 3)
emptyheart = escalar(emptyheart, 3)
pygame.display.set_caption("Esquiva al Dragón")
pygame.display.set_icon(icon)
game_logic.cargar_tamanos()

BTN_W = img_play.get_width() * 5
BTN_H = img_play.get_height() * 5

menumusic = pygame.mixer.Sound("music/OST_music_menu.wav")
shopmusic = pygame.mixer.Sound("music/Ost music tienda.wav")
jefemusic = pygame.mixer.Sound("music/OST music jefe.wav")
musicaganar = pygame.mixer.Sound("music/OST music ganar.wav")
musicaperder = pygame.mixer.Sound("music/OST music perder.wav")
canal_menu = pygame.mixer.Channel(0)
canal_tienda = pygame.mixer.Channel(1)
canal_jefe = pygame.mixer.Channel(2)
canal_ganar = pygame.mixer.Channel(3)
canal_perder = pygame.mixer.Channel(4)
VOL_GANAR = 0.6
canal_menu.play(menumusic, loops=-1)
canal_tienda.play(shopmusic, loops=-1)
canal_jefe.play(jefemusic, loops=-1)
canal_menu.set_volume(1.0)
canal_tienda.set_volume(0.0)
canal_jefe.set_volume(0.0)

# Barras de volumen centradas en la pantalla (en x y en y)
SLIDER_ANCHO = 600
SLIDER_ALTO = 18
SLIDER_SEPARACION = 150  # distancia vertical entre una barra y la siguiente
sliders = {}
for i, nombre_slider in enumerate(["General", "Musica", "Sonidos"]):
    centro_y = ALTO // 2 + (i - 1) * SLIDER_SEPARACION
    sliders[nombre_slider] = pygame.Rect(
        ANCHO // 2 - SLIDER_ANCHO // 2,
        centro_y - SLIDER_ALTO // 2,
        SLIDER_ANCHO,
        SLIDER_ALTO,
    )

cache_personajes = {}

app = {
    "running": True,
    "escena": "menu",
    "dt": 0.0,
    "volumen_general": 1.0,
    "volumen_musica": 1.0,
    "volumen_sonidos": 1.0,
    "mezcla_menu": 1.0,
    "mezcla_tienda": 0.0,
    "mezcla_jefe": 0.0,
    "mezcla_ganar": 0.0,
    "mezcla_perder": 0.0,
    "arrastrando": None,
    "facen": 0,
    "colorn": 0,
    "facen2": 1,
    "colorn2": 2,
    "modo": None,
    "partida": None,
    "imagenes": [],
    "mejorpuntuacion": 0,
    "resultado": None,
    "es_host": False,
    "ip_texto": "127.0.0.1",
    "mensaje_lan": "",
    "esperando_revancha": False,
    "ip_local": server.obtener_ip_local(),
}


def armar_personaje(num_cara, num_color, escala, paso=0):
    # paso 0 = cuadro normal, paso 1 = cuadro agachado de la caminata
    num_cara = num_cara % total_caras
    num_color = num_color % len(colores)
    clave = (num_cara, num_color, escala, paso)
    if clave in cache_personajes:
        return cache_personajes[clave]
    cara_base = cargar(f"sprites/skin/caras/{num_cara}.png")
    piel = skin_pasos[paso].copy()
    piel.fill(colores[num_color], special_flags=pygame.BLEND_RGBA_MULT)
    imagen = pygame.Surface(player_base.get_size(), pygame.SRCALPHA)
    imagen.blit(piel, (0, 0))
    imagen.blit(player_pasos[paso], (0, 0))
    if paso == 0:
        imagen.blit(cara_base, (0, 0))
    else:
        # Al agacharse, la cabeza y el torso bajan 1 pixel pero las piernas no,
        # asi que la cara (y lo que algunas caras pintan en el cuerpo) baja igual
        ancho, alto = cara_base.get_size()
        arriba = pygame.Rect(0, 0, ancho, FILA_PIERNAS)
        abajo = pygame.Rect(0, FILA_PIERNAS, ancho, alto - FILA_PIERNAS)
        imagen.blit(cara_base, (0, FILA_PIERNAS), abajo)
        imagen.blit(cara_base, (0, 1), arriba)
    imagen = escalar(imagen, escala)
    cache_personajes[clave] = imagen
    return imagen


def cuadros_personaje(num_cara, num_color, escala):
    # Lista con los 2 cuadros de la caminata de un personaje
    return [
        armar_personaje(num_cara, num_color, escala, 0),
        armar_personaje(num_cara, num_color, escala, 1),
    ]


def button(imagen, escala, x, y):
    imagen = escalar(imagen, escala)
    screen.blit(imagen, (x, y))
    return pygame.Rect(x, y, imagen.get_width(), imagen.get_height())


def render_texto(texto, fuente, color=(0, 0, 0)):
    # En las escenas con fondo oscuro el texto lleva un borde negro para que se
    # pueda leer; ademas el texto negro se cambia a blanco. En el resto de
    # escenas se dibuja como siempre.
    if app["escena"] not in FONDOS_POR_ESCENA:
        return fuente.render(texto, True, color)
    if color == (0, 0, 0):
        color = (255, 255, 255)
    borde = fuente.render(texto, True, (0, 0, 0))
    letras = fuente.render(texto, True, color)
    resultado = pygame.Surface(
        (letras.get_width() + 2, letras.get_height() + 2), pygame.SRCALPHA
    )
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            resultado.blit(borde, (1 + dx, 1 + dy))
    resultado.blit(letras, (1, 1))
    return resultado


def texto_centrado(texto, fuente, centro, color=(0, 0, 0)):
    render = render_texto(texto, fuente, color)
    screen.blit(render, render.get_rect(center=centro))


def boton_texto(texto, rect):
    if rect.collidepoint(pygame.mouse.get_pos()):
        fondo = (190, 170, 255)
    else:
        fondo = (225, 225, 225)
    pygame.draw.rect(screen, fondo, rect, border_radius=8)
    pygame.draw.rect(screen, (0, 0, 0), rect, 3, border_radius=8)
    texto_centrado(texto, fuentetitulo, rect.center)
    return rect


def mostrar_informacion(datos):
    y = 10
    for titulo, texto in datos.items():
        texto_centrado(titulo, fuentetitulo, (600, y + 20))
        texto_centrado(texto, fuenteabajo, (600, y + 65))
        y += 90


def dibujar_slider(rect, volumen, nombre):
    texto_centrado(nombre, fuenteseleccion, (rect.centerx, rect.centery - 45))
    pygame.draw.rect(screen, (150, 150, 150), rect, border_radius=8)
    ancho = int(rect.width * volumen)
    pygame.draw.rect(
        screen, (100, 50, 255), (rect.x, rect.y, ancho, rect.height), border_radius=8
    )
    # borde negro para que la barra se distinga sobre el fondo de ladrillos
    pygame.draw.rect(screen, (0, 0, 0), rect, 3, border_radius=8)
    pygame.draw.circle(screen, (0, 0, 0), (rect.x + ancho, rect.centery), 18)
    texto_centrado(
        f"{int(volumen * 100)}%", fuentedescripcion, (rect.centerx, rect.centery + 42)
    )


def actualizar_slider(rect, mouse_x):
    x_limitado = max(rect.left, min(mouse_x, rect.right))
    return (x_limitado - rect.left) / rect.width


def dibujar_flechas(cx, cy, dist_x, dist_y, ancho=12, largo=15):
    # Flechitas grises alrededor de un personaje: arriba/abajo = color,
    # izquierda/derecha = cara. dist_x y dist_y = distancia del centro a la punta.
    # ancho = media base de la flecha, largo = de la punta a la base.
    gris = (120, 120, 120)
    puntas = [
        # (punta, direccion hacia la base)
        ((cx, cy - dist_y), (0, 1)),  # arriba
        ((cx, cy + dist_y), (0, -1)),  # abajo
        ((cx - dist_x, cy), (1, 0)),  # izquierda
        ((cx + dist_x, cy), (-1, 0)),  # derecha
    ]
    for (px, py), (dx, dy) in puntas:
        bx, by = px + dx * largo, py + dy * largo  # centro de la base
        pygame.draw.polygon(
            screen,
            gris,
            [
                (px, py),
                (bx + dy * ancho, by + dx * ancho),
                (bx - dy * ancho, by - dx * ancho),
            ],
        )


def dibujar_selector(imagen, nombre, controles, centro_x):
    centro_y = SELECCION_CENTRO_Y
    texto_centrado(nombre, fuentetitulo, (centro_x, 105))
    screen.blit(imagen, imagen.get_rect(center=(centro_x, centro_y)))
    # flechas separadas 8 px del personaje, igual que en la tienda
    dibujar_flechas(
        centro_x,
        centro_y,
        imagen.get_width() // 2 + 8 + FLECHA_VS_LARGO,
        imagen.get_height() // 2 + 8 + FLECHA_VS_LARGO,
        FLECHA_VS_ANCHO,
        FLECHA_VS_LARGO,
    )
    for i in range(len(controles)):
        texto_centrado(controles[i], fuenteabajo, (centro_x, 490 + i * 24))


def dibujar_vidas(vida, x, nombre):
    for i in range(3):
        if i < vida:
            screen.blit(heart, (x + i * 50, 10))
        else:
            screen.blit(emptyheart, (x + i * 50, 10))
    if nombre != "":
        screen.blit(render_texto(nombre, fuenteabajo), (x, 62))


def dibujar_jugador(imagen, x, y, iframes, etiqueta):
    if iframes > 0 and int(iframes * 10) % 2 == 0:
        return
    screen.blit(imagen, (x, y))
    if etiqueta != "":
        texto_centrado(etiqueta, fuenteabajo, (x + imagen.get_width() / 2, y - 8))


def dibujar_dragon():
    # Usa el reloj de pygame para que la animacion sea continua en todos los modos
    t = pygame.time.get_ticks() / 1000
    centro_x = game_logic.POS_DRAGON[0] + dragon.get_width() / 2
    centro_y = game_logic.POS_DRAGON[1] + dragon.get_height() / 2

    # 1) Auras justo detras del dragon (se dibujan primero para quedar detras),
    #    girando sobre su propio eje y creciendo / achicandose
    for i in range(CANTIDAD_AURAS):
        cuadro = aura_cuadros[(int(t * CUADROS_POR_SEG_AURA) + i) % len(aura_cuadros)]
        # Tamano: el seno va de -1 a 1, se pasa a 0..1 y luego al rango MIN..MAX.
        # Cada aura va desfasada: cuando una esta grande, la otra esta pequena.
        fase = i * 2 * math.pi / CANTIDAD_AURAS
        pulso = (math.sin(t * PULSOS_POR_SEG_AURA * 2 * math.pi + fase) + 1) / 2
        escala = ESCALA_AURA_MIN + (ESCALA_AURA_MAX - ESCALA_AURA_MIN) * pulso
        lado = int(cuadro.get_width() * escala)
        imagen = pygame.transform.scale(cuadro, (lado, lado))
        # Giro: las auras pares giran en un sentido y las impares en el otro,
        # y empiezan rotadas 45 grados entre si para que las puntas no coincidan
        sentido = 1 if i % 2 == 0 else -1
        angulo = sentido * t * VUELTAS_POR_SEG_AURA * 360 + i * 45
        imagen = pygame.transform.rotate(imagen, angulo)
        # rotate cambia el tamano de la imagen, por eso se centra con get_rect
        screen.blit(imagen, imagen.get_rect(center=(centro_x, centro_y)))

    # 2) El dragon encima, cambiando de cuadro en orden
    cuadro = dragon_cuadros[int(t * CUADROS_POR_SEG_DRAGON) % len(dragon_cuadros)]
    screen.blit(cuadro, game_logic.POS_DRAGON)


def cuadro_caminata():
    # Devuelve 0 o 1: que cuadro toca dibujar. Usa el reloj de pygame, asi que
    # los personajes suben y bajan todo el tiempo, se muevan o no
    t = pygame.time.get_ticks() / 1000
    return int(t * PASOS_POR_SEG) % 2


def dibujar_partida(estado, imagenes, etiquetas, nombres):
    dibujar_dragon()
    for bala in estado["b"]:
        screen.blit(disparo, (bala[0], bala[1]))
    for i in range(len(estado["j"])):
        x, y, vida, iframes = estado["j"][i]
        # imagenes[i] trae los 2 cuadros de la caminata del jugador i
        cuadro = cuadro_caminata()
        dibujar_jugador(imagenes[i][cuadro], x, y, iframes, etiquetas[i])
        if i == 0:
            dibujar_vidas(vida, 10, nombres[i])
        else:
            dibujar_vidas(vida, 1040, nombres[i])
    texto_centrado(str(int(estado["t"])), fuentetitulo, (600, 20))


def clic(evento):
    return evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1


def teclas_movimiento(teclas, usar_wasd, usar_flechas):
    entrada = game_logic.entrada_vacia()
    if usar_wasd:
        if teclas[pygame.K_w]:
            entrada["up"] = True
        if teclas[pygame.K_a]:
            entrada["left"] = True
        if teclas[pygame.K_s]:
            entrada["down"] = True
        if teclas[pygame.K_d]:
            entrada["right"] = True
    if usar_flechas:
        if teclas[pygame.K_UP]:
            entrada["up"] = True
        if teclas[pygame.K_LEFT]:
            entrada["left"] = True
        if teclas[pygame.K_DOWN]:
            entrada["down"] = True
        if teclas[pygame.K_RIGHT]:
            entrada["right"] = True
    return entrada


def suavizar(valor):
    return valor * valor * (3 - 2 * valor)


def actualizar_musica(dt):
    paso = dt / 1.0
    escena = app["escena"]
    musica_resultado = None
    if escena == "resultado":
        musica_resultado = app["resultado"].get("musica")

    if escena in ("tienda", "juego", "lan_juego", "resultado"):
        app["mezcla_menu"] = max(0.0, app["mezcla_menu"] - paso)
    else:
        app["mezcla_menu"] = min(1.0, app["mezcla_menu"] + paso)
    if escena == "tienda":
        app["mezcla_tienda"] = min(1.0, app["mezcla_tienda"] + paso)
    else:
        app["mezcla_tienda"] = max(0.0, app["mezcla_tienda"] - paso)

    jefe_activo = escena in ("juego", "lan_juego")
    if escena == "resultado" and musica_resultado is None:
        jefe_activo = True
    if jefe_activo:
        app["mezcla_jefe"] = min(1.0, app["mezcla_jefe"] + paso)
    else:
        app["mezcla_jefe"] = max(0.0, app["mezcla_jefe"] - paso)

    if musica_resultado == "ganar":
        app["mezcla_ganar"] = min(1.0, app["mezcla_ganar"] + paso)
    else:
        app["mezcla_ganar"] = max(0.0, app["mezcla_ganar"] - paso)
    if musica_resultado == "perder":
        app["mezcla_perder"] = min(1.0, app["mezcla_perder"] + paso)
    else:
        app["mezcla_perder"] = max(0.0, app["mezcla_perder"] - paso)

    base = app["volumen_musica"] * app["volumen_general"]
    canal_menu.set_volume(suavizar(app["mezcla_menu"]) * base)
    canal_tienda.set_volume(suavizar(app["mezcla_tienda"]) * base)
    canal_jefe.set_volume(suavizar(app["mezcla_jefe"]) * base)
    canal_ganar.set_volume(suavizar(app["mezcla_ganar"]) * base * VOL_GANAR)
    canal_perder.set_volume(suavizar(app["mezcla_perder"]) * base)

    if app["mezcla_ganar"] <= 0.0 and musica_resultado != "ganar":
        canal_ganar.stop()
    if app["mezcla_perder"] <= 0.0 and musica_resultado != "perder":
        canal_perder.stop()


def iniciar_musica_resultado(tipo):
    if tipo == "ganar":
        app["mezcla_ganar"] = 0.0
        canal_ganar.play(musicaganar, loops=-1)
        canal_ganar.set_volume(0.0)
    elif tipo == "perder":
        app["mezcla_perder"] = 0.0
        canal_perder.play(musicaperder, loops=-1)
        canal_perder.set_volume(0.0)


def escena_menu(eventos):
    texto = f"Mejor Puntuación: {app['mejorpuntuacion']}"
    screen.blit(render_texto(texto, fuentetitulo), (950, 10))
    # Titulo centrado arriba, sobre el cielo negro del fondo
    screen.blit(titulo, titulo.get_rect(midtop=(ANCHO // 2, TITULO_Y)))
    # Botones debajo del titulo
    play_rect = button(img_play, 5, 520, BOTONES_Y)
    shop_rect = button(img_shop, 5, 520, BOTONES_Y + 100)
    exit_rect = button(img_exit, 5, 520, BOTONES_Y + 200)
    info_rect = button(info, 3, 5, 5)
    config_rect = button(configuracion, 2.9, 55, 7)
    for ev in eventos:
        if clic(ev):
            if play_rect.collidepoint(ev.pos):
                app["escena"] = "modos"
            elif shop_rect.collidepoint(ev.pos):
                app["escena"] = "tienda"
            elif exit_rect.collidepoint(ev.pos):
                app["running"] = False
            elif info_rect.collidepoint(ev.pos):
                app["escena"] = "info"
            elif config_rect.collidepoint(ev.pos):
                app["escena"] = "config"


def escena_modos(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado("Elige un modo de juego", fuentemodos, (600, 130))
    # Botones dentro de la puerta del fondo (el arco empieza en y = 210)
    single_rect = button(img_single, 5, 520, MODOS_Y)
    vs_rect = button(img_vs, 5, 520, MODOS_Y + 100)
    lan_rect = button(img_lan, 5, 520, MODOS_Y + 200)
    x_texto = 520 + BTN_W + 25
    rects = [single_rect, vs_rect, lan_rect]
    textos = [
        "Un jugador",
        "Dos jugadores en este PC",
        "Dos jugadores en red (por IP)",
    ]
    for i in range(3):
        render = render_texto(textos[i], fuentedescripcion)
        screen.blit(render, render.get_rect(midleft=(x_texto, rects[i].centery)))
    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                app["escena"] = "menu"
            elif single_rect.collidepoint(ev.pos):
                iniciar_local("single")
            elif vs_rect.collidepoint(ev.pos):
                app["escena"] = "seleccion"
            elif lan_rect.collidepoint(ev.pos):
                app["mensaje_lan"] = ""
                app["escena"] = "lan_menu"
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            app["escena"] = "menu"


def escena_tienda(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    # Personaje centrado sobre el papel del pergamino de fondotienda
    personaje = armar_personaje(app["facen"], app["colorn"], TIENDA_ESCALA)
    screen.blit(personaje, personaje.get_rect(center=TIENDA_CENTRO))
    # Flechas mas grandes que en el VS, separadas 8 px del personaje
    dibujar_flechas(
        TIENDA_CENTRO[0],
        TIENDA_CENTRO[1],
        personaje.get_width() // 2 + 8 + FLECHA_TIENDA_LARGO,
        personaje.get_height() // 2 + 8 + FLECHA_TIENDA_LARGO,
        FLECHA_TIENDA_ANCHO,
        FLECHA_TIENDA_LARGO,
    )
    texto_centrado(
        "Izquierda/Derecha: cara    Arriba/Abajo: color", fuenteabajo, (600, 560)
    )
    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                app["escena"] = "menu"
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_RIGHT:
                app["facen"] = (app["facen"] + 1) % total_caras
            elif ev.key == pygame.K_LEFT:
                app["facen"] = (app["facen"] - 1) % total_caras
            elif ev.key == pygame.K_UP:
                app["colorn"] = (app["colorn"] + 1) % len(colores)
            elif ev.key == pygame.K_DOWN:
                app["colorn"] = (app["colorn"] - 1) % len(colores)


def escena_info(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    mostrar_informacion(escenas.informacion)
    for ev in eventos:
        if clic(ev) and menu_rect.collidepoint(ev.pos):
            app["escena"] = "menu"


def escena_config(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                app["escena"] = "menu"
            for nombre, rect in sliders.items():
                if rect.inflate(40, 30).collidepoint(ev.pos):
                    app["arrastrando"] = nombre
                    break
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            app["arrastrando"] = None
    if app["arrastrando"] is not None:
        valor = actualizar_slider(
            sliders[app["arrastrando"]], pygame.mouse.get_pos()[0]
        )
        if app["arrastrando"] == "General":
            app["volumen_general"] = valor
        elif app["arrastrando"] == "Musica":
            app["volumen_musica"] = valor
        else:
            app["volumen_sonidos"] = valor
    dibujar_slider(sliders["General"], app["volumen_general"], "Volumen general")
    dibujar_slider(sliders["Musica"], app["volumen_musica"], "Musica")
    dibujar_slider(sliders["Sonidos"], app["volumen_sonidos"], "Efectos de sonido")


def escena_seleccion(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado("Elijan sus personajes", fuenteseleccion, (600, 75))
    texto_centrado("VS", fuentegrande, (600, 260))
    dibujar_selector(
        armar_personaje(app["facen"], app["colorn"], SELECCION_ESCALA),
        "Jugador 1",
        ["W/S: color", "A/D: cara"],
        300,
    )
    dibujar_selector(
        armar_personaje(app["facen2"], app["colorn2"], SELECCION_ESCALA),
        "Jugador 2",
        ["Flechas arriba/abajo: color", "Flechas izquierda/derecha: cara"],
        900,
    )
    jugar_rect = button(img_play, 5, 520, 470)
    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                app["escena"] = "modos"
            elif jugar_rect.collidepoint(ev.pos):
                iniciar_local("vs")
        elif ev.type == pygame.KEYDOWN:
            tecla = ev.key
            if tecla == pygame.K_w:
                app["colorn"] = (app["colorn"] + 1) % len(colores)
            elif tecla == pygame.K_s:
                app["colorn"] = (app["colorn"] - 1) % len(colores)
            elif tecla == pygame.K_d:
                app["facen"] = (app["facen"] + 1) % total_caras
            elif tecla == pygame.K_a:
                app["facen"] = (app["facen"] - 1) % total_caras
            elif tecla == pygame.K_UP:
                app["colorn2"] = (app["colorn2"] + 1) % len(colores)
            elif tecla == pygame.K_DOWN:
                app["colorn2"] = (app["colorn2"] - 1) % len(colores)
            elif tecla == pygame.K_RIGHT:
                app["facen2"] = (app["facen2"] + 1) % total_caras
            elif tecla == pygame.K_LEFT:
                app["facen2"] = (app["facen2"] - 1) % total_caras
            elif tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
                iniciar_local("vs")
            elif tecla == pygame.K_ESCAPE:
                app["escena"] = "modos"


def iniciar_local(modo):
    app["modo"] = modo
    if modo == "single":
        app["partida"] = game_logic.crear_partida(1)
        app["imagenes"] = [cuadros_personaje(app["facen"], app["colorn"], 5)]
    else:
        app["partida"] = game_logic.crear_partida(2)
        app["imagenes"] = [
            cuadros_personaje(app["facen"], app["colorn"], 5),
            cuadros_personaje(app["facen2"], app["colorn2"], 5),
        ]
    app["escena"] = "juego"


def construir_resultado(estado, previews, modo, mi_id):
    g = estado["g"]
    musica = None
    if modo == "single":
        mensaje = "Fin del juego"
        imagenes = [previews[0]]
    elif g == EMPATE:
        mensaje = "Empate"
        imagenes = previews
    elif modo == "lan":
        if g == mi_id:
            mensaje = "¡Ganaste!"
            musica = "ganar"
        else:
            mensaje = "Perdiste"
            musica = "perder"
        imagenes = [previews[g]]
    else:
        mensaje = f"Gana el Jugador {g + 1}"
        imagenes = [previews[g]]
    return {
        "modo": modo,
        "mensaje": mensaje,
        "imagenes": imagenes,
        "tiempo": int(estado["t"]),
        "musica": musica,
    }


def escena_juego(eventos):
    teclas = pygame.key.get_pressed()
    if app["modo"] == "single":
        entradas = [teclas_movimiento(teclas, True, True)]
        etiquetas = [""]
        nombres = [""]
    else:
        entradas = [
            teclas_movimiento(teclas, True, False),
            teclas_movimiento(teclas, False, True),
        ]
        etiquetas = ["J1", "J2"]
        nombres = ["Jugador 1", "Jugador 2"]

    game_logic.actualizar_partida(app["partida"], app["dt"], entradas)
    estado = game_logic.estado_partida(app["partida"])
    dibujar_partida(estado, app["imagenes"], etiquetas, nombres)

    if app["modo"] == "single":
        app["mejorpuntuacion"] = max(app["mejorpuntuacion"], int(estado["t"]))

    for ev in eventos:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            if app["modo"] == "single":
                app["escena"] = "modos"
            else:
                app["escena"] = "seleccion"
            return

    if estado["fin"]:
        previews = [armar_personaje(app["facen"], app["colorn"], RESULTADO_ESCALA)]
        if app["modo"] == "vs":
            previews.append(
                armar_personaje(app["facen2"], app["colorn2"], RESULTADO_ESCALA)
            )
        app["resultado"] = construir_resultado(estado, previews, app["modo"], None)
        app["escena"] = "resultado"


def pedir_revancha():
    if app["resultado"]["modo"] == "lan":
        if not app["esperando_revancha"]:
            app["esperando_revancha"] = True
            client.pedir_revancha()
    else:
        iniciar_local(app["resultado"]["modo"])


def volver_al_menu():
    salir_lan()
    app["escena"] = "menu"


def escena_resultado(eventos):
    r = app["resultado"]
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado(r["mensaje"], fuentegrande, (600, 75))
    # Personaje(s) centrados en la pantalla; en un empate van lado a lado
    espacio = r["imagenes"][0].get_width() + 60
    inicio = ANCHO / 2 - espacio * (len(r["imagenes"]) - 1) / 2
    for i in range(len(r["imagenes"])):
        imagen = r["imagenes"][i]
        screen.blit(imagen, imagen.get_rect(center=(inicio + i * espacio, ALTO // 2)))
    abajo = ALTO // 2 + r["imagenes"][0].get_height() // 2
    texto_centrado(
        f"Duracion de la partida: {r['tiempo']} s", fuentetitulo, (600, abajo + 25)
    )
    if r["modo"] == "single":
        texto_centrado(
            f"Mejor puntuación: {app['mejorpuntuacion']}",
            fuentetitulo,
            (600, abajo + 52),
        )
    revancha_rect = button(img_play, 5, 520, abajo + 72)

    if r["modo"] == "lan":
        if client.cli["error"] != "" or client.cli["desconectado"]:
            app["mensaje_lan"] = client.cli["error"] or "El otro jugador se desconectó"
            salir_lan()
            app["escena"] = "lan_menu"
            return
        if app["esperando_revancha"]:
            texto_centrado("Esperando al rival...", fuentetitulo, (600, 160))
        if client.cli["fase"] in ("cuenta", "jugando"):
            app["esperando_revancha"] = False
            app["escena"] = "lan_juego"
            return

    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                volver_al_menu()
            elif revancha_rect.collidepoint(ev.pos):
                pedir_revancha()
        elif ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                pedir_revancha()
            elif ev.key == pygame.K_ESCAPE:
                if r["modo"] == "vs":
                    app["escena"] = "seleccion"
                elif r["modo"] == "single":
                    app["escena"] = "modos"
                else:
                    volver_al_menu()


def salir_lan():
    client.cerrar_cliente()
    server.detener_servidor()
    app["es_host"] = False
    app["esperando_revancha"] = False


def crear_partida_lan():
    salir_lan()
    try:
        server.iniciar_servidor(server.PUERTO)
    except OSError:
        app["mensaje_lan"] = (
            f"No se pudo crear la partida (puerto {server.PUERTO} ocupado)"
        )
        return
    app["es_host"] = True
    client.conectar("127.0.0.1", server.PUERTO, app["facen"], app["colorn"])
    app["mensaje_lan"] = ""
    app["escena"] = "lan_espera"


def unirse_partida_lan():
    texto = app["ip_texto"].strip()
    if texto == "":
        app["mensaje_lan"] = "Escribe la IP del anfitrión"
        return
    ip = texto
    puerto = server.PUERTO
    if ":" in texto:
        ip, separador, texto_puerto = texto.rpartition(":")
        try:
            puerto = int(texto_puerto)
        except ValueError:
            app["mensaje_lan"] = "Puerto inválido"
            return
    salir_lan()
    client.conectar(ip, puerto, app["facen"], app["colorn"])
    app["mensaje_lan"] = ""
    app["escena"] = "lan_espera"


def escena_lan_menu(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado("Modo LAN", fuentegrande, (600, 110))
    # Botones pixel art de 73x16 escalados por LAN_BOTON_ESCALA, centrados en x
    ancho_boton = img_crear.get_width() * LAN_BOTON_ESCALA
    x_boton = ANCHO // 2 - ancho_boton // 2
    # Todo desde "Crear partida" hacia abajo se ubica respecto a LAN_Y,
    # que deja el boton al nivel de la puerta del fondo
    y = LAN_Y
    crear_rect = button(img_crear, LAN_BOTON_ESCALA, x_boton, y)
    texto_centrado("Únete a una partida", fuentetitulo, (600, y + 105))
    texto_centrado("IP del anfitrión (ej. 192.168.1.20)", fuenteabajo, (600, y + 135))
    caja = pygame.Rect(x_boton, y + 155, ancho_boton, 45)
    pygame.draw.rect(screen, (255, 255, 255), caja)
    pygame.draw.rect(screen, (0, 0, 0), caja, 2)
    cursor = ""
    if (pygame.time.get_ticks() // 500) % 2 == 0:
        cursor = "|"
    texto_ip = fuentetitulo.render(app["ip_texto"] + cursor, True, (0, 0, 0))
    screen.blit(texto_ip, (caja.x + 10, caja.y + 14))
    unirse_rect = button(img_unirse, LAN_BOTON_ESCALA, x_boton, y + 220)
    if app["mensaje_lan"] != "":
        texto_centrado(app["mensaje_lan"], fuentetitulo, (600, y + 305), (255, 80, 80))
    personaje = armar_personaje(app["facen"], app["colorn"], LAN_PERSONAJE_ESCALA)
    screen.blit(personaje, personaje.get_rect(center=(1000, 300)))
    abajo_personaje = 300 + personaje.get_height() // 2
    texto_centrado("Tu personaje", fuentetitulo, (1000, abajo_personaje + 25))
    texto_centrado("(cámbialo en la tienda)", fuenteabajo, (1000, abajo_personaje + 50))

    for ev in eventos:
        if clic(ev):
            if menu_rect.collidepoint(ev.pos):
                app["escena"] = "modos"
            elif crear_rect.collidepoint(ev.pos):
                crear_partida_lan()
            elif unirse_rect.collidepoint(ev.pos):
                unirse_partida_lan()
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                app["escena"] = "modos"
            elif ev.key == pygame.K_BACKSPACE:
                app["ip_texto"] = app["ip_texto"][:-1]
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                unirse_partida_lan()
            elif ev.unicode != "" and len(app["ip_texto"]) < 40:
                if ev.unicode.isalnum() or ev.unicode in ".:-":
                    app["ip_texto"] += ev.unicode


def escena_lan_espera(eventos):
    if client.cli["error"] != "" or client.cli["desconectado"]:
        app["mensaje_lan"] = client.cli["error"] or "Se perdió la conexión"
        salir_lan()
        app["escena"] = "lan_menu"
        return
    if client.cli["fase"] in ("cuenta", "jugando"):
        app["escena"] = "lan_juego"
        return

    # Boton pixel art, mismo tamano que Crear partida / Unirse
    ancho_boton = img_cancelar.get_width() * LAN_BOTON_ESCALA
    cancelar_rect = button(
        img_cancelar, LAN_BOTON_ESCALA, ANCHO // 2 - ancho_boton // 2, 460
    )
    if app["es_host"]:
        texto_centrado("Esperando al otro jugador...", fuentegrande, (600, 150))
        texto_centrado("IP para unirse:", fuentetitulo, (600, 260))
        texto_centrado(app["ip_local"], fuentegrande, (600, 320))
        texto_centrado(f"Puerto {server.PUERTO}", fuentetitulo, (600, 380))
    else:
        texto_centrado("Conectado. Esperando el inicio...", fuentegrande, (600, 150))
    for ev in eventos:
        if clic(ev):
            if cancelar_rect.collidepoint(ev.pos):
                salir_lan()
                app["escena"] = "lan_menu"
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            salir_lan()
            app["escena"] = "lan_menu"


def escena_lan_juego(eventos):
    if client.cli["error"] != "" or client.cli["desconectado"]:
        app["mensaje_lan"] = client.cli["error"] or "El otro jugador se desconectó"
        salir_lan()
        app["escena"] = "lan_menu"
        return

    mov = teclas_movimiento(pygame.key.get_pressed(), True, True)
    client.enviar_input(mov["up"], mov["left"], mov["down"], mov["right"])

    estado = client.cli["estado"]
    skins = client.cli["skins"]
    if estado is None or skins is None:
        texto_centrado("Preparando partida...", fuentetitulo, (600, 300))
    else:
        mi_id = client.cli["id"]
        imagenes = []
        previews = []
        for cara, color in skins:
            imagenes.append(cuadros_personaje(cara, color, 5))
            previews.append(armar_personaje(cara, color, RESULTADO_ESCALA))
        etiquetas = ["J1", "J2"]
        etiquetas[mi_id] = etiquetas[mi_id] + " (tú)"
        dibujar_partida(estado, imagenes, etiquetas, ["Jugador 1", "Jugador 2"])
        if client.cli["fase"] == "cuenta":
            numero = max(1, math.ceil(client.cli["cuenta"]))
            texto_centrado(str(numero), fuentegrande, (600, 120))
            texto_centrado("¡Prepárate!", fuentetitulo, (600, 160))
        if estado["fin"]:
            app["modo"] = "lan"
            app["resultado"] = construir_resultado(estado, previews, "lan", mi_id)
            app["esperando_revancha"] = False
            iniciar_musica_resultado(app["resultado"]["musica"])
            app["escena"] = "resultado"
            return

    for ev in eventos:
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            salir_lan()
            app["escena"] = "modos"
            return


def main():
    reloj = pygame.time.Clock()
    while app["running"]:
        app["dt"] = min(reloj.tick(60) / 1000, 0.1)
        eventos = pygame.event.get()
        for ev in eventos:
            if ev.type == pygame.QUIT:
                app["running"] = False

        server.actualizar_servidor(app["dt"])
        client.actualizar_cliente()
        actualizar_musica(app["dt"])
        escena = app["escena"]
        if escena in FONDOS_POR_ESCENA:
            screen.blit(FONDOS_POR_ESCENA[escena], (0, 0))
        else:
            screen.fill((255, 255, 255))

        if escena == "menu":
            escena_menu(eventos)
        elif escena == "modos":
            escena_modos(eventos)
        elif escena == "tienda":
            escena_tienda(eventos)
        elif escena == "info":
            escena_info(eventos)
        elif escena == "config":
            escena_config(eventos)
        elif escena == "seleccion":
            escena_seleccion(eventos)
        elif escena == "juego":
            escena_juego(eventos)
        elif escena == "resultado":
            escena_resultado(eventos)
        elif escena == "lan_menu":
            escena_lan_menu(eventos)
        elif escena == "lan_espera":
            escena_lan_espera(eventos)
        elif escena == "lan_juego":
            escena_lan_juego(eventos)

        pygame.display.flip()
    salir_lan()
    pygame.quit()


main()
