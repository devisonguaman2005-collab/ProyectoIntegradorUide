# -----------------------------------------------------------------------------
# 1. IMPORTACIONES E INICIO DE PYGAME
# -----------------------------------------------------------------------------
import math
import os

import pygame

import client
import escenas
import game_logic
import server
from game_logic import ALTO, ANCHO, EMPATE

pygame.init()
screen = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Esquiva al Dragón")

colores = escenas.colores

# Fuentes (None = la fuente por defecto de pygame, el número es el tamaño)
fuenteabajo = pygame.font.Font(None, 20)  # textos pequeños
fuentedescripcion = pygame.font.Font(None, 28)  # textos junto a los botones de modo
fuentetitulo = pygame.font.Font(None, 30)  # títulos normales
fuenteseleccion = pygame.font.Font(None, 42)  # "Elijan sus personajes" y volumen
fuentemodos = pygame.font.Font(None, 50)  # "Elige un modo de juego"
fuentegrande = pygame.font.Font(None, 70)  # títulos grandes


# -----------------------------------------------------------------------------
# 2. AJUSTES DE DISEÑO (tamaños y posiciones de cada pantalla)
#    La "escala" es cuántas veces se agranda el sprite original.
# -----------------------------------------------------------------------------
# Pantalla principal
TITULO_ESCALA = 7  # tamaño del título (7 = 812x231 px)
TITULO_Y = 30  # distancia del título al borde de arriba
BOTONES_Y = 290  # altura del primer botón del menú (los otros van 100 px más abajo)

# Pantalla de modos de juego
MODOS_Y = 280  # altura del primer botón (dentro de la puerta del fondo)

# Tienda
TIENDA_ESCALA = 20  # tamaño del personaje (20 = 320x320 px)
TIENDA_CENTRO = (615, 335)  # centro del papel del pergamino de fondotienda
FLECHA_TIENDA_ANCHO = 15  # media base de las flechitas
FLECHA_TIENDA_LARGO = 20  # largo de las flechitas

# Selección de skins en VS
SELECCION_ESCALA = 16  # tamaño de los personajes (16 = 256 px)
SELECCION_CENTRO_Y = 300  # altura del centro de los personajes
FLECHA_VS_ANCHO = 15  # media base de las flechitas
FLECHA_VS_LARGO = 20  # largo de las flechitas

# Pantallas LAN
LAN_BOTON_ESCALA = 3  # botones Crear partida / Unirse / Cancelar (3 = 219x48 px)
LAN_PERSONAJE_ESCALA = 18  # tamaño del personaje (18 = 288 px)
LAN_Y = 245  # altura del botón Crear partida (lo de abajo se mueve con él)

# Fin de la partida
RESULTADO_ESCALA = 18  # tamaño del personaje (18 = 288 px)

# Barras de volumen
SLIDER_ANCHO = 600
SLIDER_ALTO = 18
SLIDER_SEPARACION = 150  # distancia vertical entre una barra y la siguiente

# Animación de los personajes (sube y baja todo el tiempo)
FILA_PIERNAS = 12  # desde esta fila del sprite (16x16) empiezan las piernas
PASOS_POR_SEG = 10  # cuántas veces por segundo cambia de cuadro

# Animación del dragón y sus auras
CUADROS_POR_SEG_DRAGON = 5  # velocidad del aleteo
CUADROS_POR_SEG_AURA = 10  # velocidad del destello
CANTIDAD_AURAS = 2  # auras apiladas detrás del dragón
VUELTAS_POR_SEG_AURA = 0.25  # giro sobre su eje: una vuelta cada 4 segundos
ESCALA_AURA_MIN = 15  # tamaño más pequeño (veces el sprite original)
ESCALA_AURA_MAX = 25  # tamaño más grande
PULSOS_POR_SEG_AURA = 0.50  # crece y se achica una vez cada 2 segundos


# -----------------------------------------------------------------------------
# 3. CARGA DE IMÁGENES
# -----------------------------------------------------------------------------
# Carga una imagen desde un archivo. Con convertir=True la prepara para
# dibujarse rápido conservando la transparencia.
def cargar(ruta, convertir=True):
    imagen = pygame.image.load(ruta)
    if convertir:
        imagen = imagen.convert_alpha()
    return imagen


# Devuelve una copia de la imagen agrandada (o achicada) "escala" veces.
def escalar(imagen, escala):
    ancho = int(imagen.get_width() * escala)
    alto = int(imagen.get_height() * escala)
    return pygame.transform.scale(imagen, (ancho, alto))


# Personajes: 2 cuadros para la caminata (0 = normal, 1 = agachado)
player_pasos = [cargar("sprites/skin/player1.png"), cargar("sprites/skin/player2.png")]
skin_pasos = [cargar("sprites/skin/skin1.png"), cargar("sprites/skin/skin2.png")]
# Cuántas caras hay en sprites/skin/caras (archivos 0.png, 1.png, ...)
total_caras = len([f for f in os.listdir("sprites/skin/caras") if f[:-4].isdigit()])

# Botones del menú (se guardan pequeños y se agrandan al dibujarlos)
img_play = cargar("sprites/play.png", False)
img_shop = cargar("sprites/shop.png", False)
img_exit = cargar("sprites/exit.png", False)
img_menu = cargar("sprites/menu.png", False)  # flecha para volver
img_vs = cargar("sprites/vs.png", False)
img_lan = cargar("sprites/lan.png", False)
img_info = cargar("sprites/informacion.png")
img_config = cargar("sprites/configuracion.png")
# Botones de las pantallas LAN (73x16, mismo estilo pixel art que play/shop/exit)
img_crear = cargar("sprites/crear.png", False)
img_unirse = cargar("sprites/unirse.png", False)
img_cancelar = cargar("sprites/cancelar.png", False)
# Título "ESQUIVA AL DRAGÓN" (pixel art de 116x33 con la paleta del dragón)
titulo = escalar(cargar("sprites/titulo.png"), TITULO_ESCALA)

# Partida
heart = escalar(cargar("sprites/heart.png"), 3)
emptyheart = escalar(cargar("sprites/empty_heart.png"), 3)
disparo = escalar(cargar("sprites/disparo.png"), 2)
# Dragón: 4 cuadros del aleteo, se muestran en orden 1 -> 2 -> 3 -> 4 -> 1 ...
dragon_cuadros = [
    escalar(cargar(f"sprites/texturas nuevas/dragon{i}.png"), 7) for i in range(1, 5)
]
# Auras: 3 cuadros del destello. Se guardan sin escalar porque su tamaño
# cambia en cada frame (crecen y se achican)
aura_cuadros = [
    cargar(f"sprites/texturas nuevas/auradragon{i}.png") for i in range(1, 4)
]

# Icono de la ventana: el primer cuadro del dragón (32x32)
pygame.display.set_icon(cargar("sprites/texturas nuevas/dragon1.png"))

# Tamaños reales de personaje, bala y dragón para las colisiones
game_logic.cargar_tamanos()


# -----------------------------------------------------------------------------
# 4. FONDOS DE PANTALLA
# -----------------------------------------------------------------------------
# Escala un fondo por un número entero (así los píxeles se ven parejos) hasta
# cubrir toda la ventana. Si sobra imagen recorta los lados y la parte de
# arriba, o la de abajo si recortar_abajo es True.
def fondo_pantalla(imagen, recortar_abajo=False):
    escala = math.ceil(max(ANCHO / imagen.get_width(), ALTO / imagen.get_height()))
    grande = escalar(imagen, escala)
    resultado = pygame.Surface((ANCHO, ALTO))
    resultado.fill((0, 0, 0))  # por si el sprite tiene píxeles transparentes
    x = (ANCHO - grande.get_width()) // 2
    if recortar_abajo:
        y = 0
    else:
        y = ALTO - grande.get_height()
    resultado.blit(grande, (x, y))
    return resultado


# Junta la pared con la puerta en arco ("fondo") y el tesoro que se ve a
# través de ella ("fondoatras"), centrado y apoyado en el borde de abajo.
def fondo_con_puerta(pared, atras):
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
# En la pantalla principal se deja ver el cielo negro de arriba (ahí va el título)
fondo_atras = fondo_pantalla(
    cargar("sprites/fondos/fondoatras.png"), recortar_abajo=True
)
fondo_modos = fondo_pantalla(
    fondo_con_puerta(
        cargar("sprites/fondos/fondo.png"), cargar("sprites/fondos/fondoatras.png")
    )
)

# Qué fondo lleva cada escena. Las que no aparecen aquí tienen fondo blanco.
FONDOS_POR_ESCENA = {
    "menu": fondo_atras,  # pantalla principal
    "modos": fondo_modos,  # selección de modo de juego
    "seleccion": fondo_modos,  # elegir skins en VS
    "lan_menu": fondo_modos,  # pantalla LAN
    "lan_espera": fondo_modos,  # esperando al otro jugador
    "tienda": fondo_tienda,  # shop
    "juego": fondo_dragon,  # partida de 1 jugador y VS local
    "lan_juego": fondo_dragon,  # partida LAN
    "config": fondo_extras,  # pantalla de volumen
    "info": fondo_extras,  # pantalla de información
    "resultado": fondo_extras,  # fin de la partida (1 jugador, VS y LAN)
}


# -----------------------------------------------------------------------------
# 5. MÚSICA
#    Las canciones del menú, la tienda y el jefe suenan siempre a la vez, cada
#    una en su canal; lo que cambia es el volumen de cada canal (ver bloque 11).
# -----------------------------------------------------------------------------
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
VOL_GANAR = 0.6  # la canción de ganar suena un poco más baja
canal_menu.play(menumusic, loops=-1)
canal_tienda.play(shopmusic, loops=-1)
canal_jefe.play(jefemusic, loops=-1)
canal_menu.set_volume(1.0)
canal_tienda.set_volume(0.0)
canal_jefe.set_volume(0.0)


# -----------------------------------------------------------------------------
# 6. ESTADO DEL JUEGO
# -----------------------------------------------------------------------------
# Todo lo que cambia mientras se juega está en este diccionario
app = {
    "running": True,  # False = cerrar el juego
    "escena": "menu",  # pantalla actual
    "dt": 0.0,  # segundos que pasaron desde el frame anterior
    # Volumen elegido por el jugador (0.0 a 1.0)
    "volumen_general": 1.0,
    "volumen_musica": 1.0,
    "volumen_sonidos": 1.0,
    # Cuánto suena cada canción en este momento (para los fundidos)
    "mezcla_menu": 1.0,
    "mezcla_tienda": 0.0,
    "mezcla_jefe": 0.0,
    "mezcla_ganar": 0.0,
    "mezcla_perder": 0.0,
    "arrastrando": None,  # barra de volumen que se está arrastrando
    # Skins: cara y color del Jugador 1 y del Jugador 2
    "facen": 0,
    "colorn": 0,
    "facen2": 1,
    "colorn2": 2,
    # Partida local
    "modo": None,  # "single", "vs" o "lan"
    "partida": None,
    "imagenes": [],  # cuadros de caminata de cada jugador
    "mejorpuntuacion": 0,
    "resultado": None,  # datos para la pantalla de fin de partida
    # Modo LAN
    "es_host": False,
    "ip_texto": "192.168.1.20",
    "mensaje_lan": "",
    "esperando_revancha": False,
    "ip_local": server.obtener_ip_local(),
}

# Rectángulos de las 3 barras de volumen, centradas en la pantalla
sliders = {}
for i, nombre_slider in enumerate(["General", "Musica", "Sonidos"]):
    centro_y = ALTO // 2 + (i - 1) * SLIDER_SEPARACION
    sliders[nombre_slider] = pygame.Rect(
        ANCHO // 2 - SLIDER_ANCHO // 2,
        centro_y - SLIDER_ALTO // 2,
        SLIDER_ANCHO,
        SLIDER_ALTO,
    )

# Personajes ya armados, para no volver a dibujarlos en cada frame
cache_personajes = {}


# -----------------------------------------------------------------------------
# 7. PERSONAJES
# -----------------------------------------------------------------------------
# Arma la imagen de un personaje juntando piel (con su color), contorno y
# cara, y la escala. paso 0 = cuadro normal, paso 1 = cuadro agachado de la
# caminata. Guarda el resultado en cache_personajes para reutilizarlo.
def armar_personaje(num_cara, num_color, escala, paso=0):
    num_cara = num_cara % total_caras
    num_color = num_color % len(colores)
    clave = (num_cara, num_color, escala, paso)
    if clave in cache_personajes:
        return cache_personajes[clave]
    cara_base = cargar(f"sprites/skin/caras/{num_cara}.png")
    piel = skin_pasos[paso].copy()
    piel.fill(colores[num_color], special_flags=pygame.BLEND_RGBA_MULT)
    imagen = pygame.Surface(player_pasos[0].get_size(), pygame.SRCALPHA)
    imagen.blit(piel, (0, 0))
    imagen.blit(player_pasos[paso], (0, 0))
    if paso == 0:
        imagen.blit(cara_base, (0, 0))
    else:
        # Al agacharse, la cabeza y el torso bajan 1 píxel pero las piernas no,
        # así que la cara (y lo que algunas caras pintan en el cuerpo) baja igual
        ancho, alto = cara_base.get_size()
        arriba = pygame.Rect(0, 0, ancho, FILA_PIERNAS)
        abajo = pygame.Rect(0, FILA_PIERNAS, ancho, alto - FILA_PIERNAS)
        imagen.blit(cara_base, (0, FILA_PIERNAS), abajo)
        imagen.blit(cara_base, (0, 1), arriba)
    imagen = escalar(imagen, escala)
    cache_personajes[clave] = imagen
    return imagen


# Devuelve una lista con los 2 cuadros de la caminata de un personaje.
def cuadros_personaje(num_cara, num_color, escala):
    return [
        armar_personaje(num_cara, num_color, escala, 0),
        armar_personaje(num_cara, num_color, escala, 1),
    ]


# Devuelve 0 o 1: qué cuadro de la caminata toca dibujar ahora. Usa el reloj
# de pygame, así todos los personajes suben y bajan al mismo ritmo.
def cuadro_caminata():
    t = pygame.time.get_ticks() / 1000
    return int(t * PASOS_POR_SEG) % 2


# -----------------------------------------------------------------------------
# 8. TEXTOS, BOTONES Y FLECHAS
# -----------------------------------------------------------------------------
# Convierte un texto en imagen. En las escenas con fondo oscuro le pone un
# borde negro para que se lea, y el texto negro se cambia a blanco.
def render_texto(texto, fuente, color=(0, 0, 0)):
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


# Dibuja un texto con su centro en el punto indicado.
def texto_centrado(texto, fuente, centro, color=(0, 0, 0)):
    render = render_texto(texto, fuente, color)
    screen.blit(render, render.get_rect(center=centro))


# Dibuja un botón (imagen escalada) en (x, y) y devuelve su rectángulo para
# poder revisar después si le hicieron clic.
def button(imagen, escala, x, y):
    imagen = escalar(imagen, escala)
    screen.blit(imagen, (x, y))
    return pygame.Rect(x, y, imagen.get_width(), imagen.get_height())


# True si el evento es un clic con el botón izquierdo del mouse.
def clic(evento):
    return evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1


# Dibuja 4 flechitas grises alrededor de un personaje (arriba/abajo = color,
# izquierda/derecha = cara). dist_x y dist_y = distancia del centro a la
# punta; ancho = media base de la flecha; largo = de la punta a la base.
def dibujar_flechas(cx, cy, dist_x, dist_y, ancho=12, largo=15):
    gris = (120, 120, 120)
    puntas = [
        # (punta, dirección hacia la base)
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


# -----------------------------------------------------------------------------
# 9. DIBUJO DE LA PARTIDA (se usa en 1 jugador, VS y LAN)
# -----------------------------------------------------------------------------
# Dibuja el dragón animado: primero sus auras (para que queden detrás),
# girando sobre su eje y creciendo/achicándose, y encima el dragón aleteando.
# Usa el reloj de pygame para que la animación sea continua en todos los modos.
def dibujar_dragon():
    t = pygame.time.get_ticks() / 1000
    centro_x = game_logic.POS_DRAGON[0] + dragon_cuadros[0].get_width() / 2
    centro_y = game_logic.POS_DRAGON[1] + dragon_cuadros[0].get_height() / 2

    for i in range(CANTIDAD_AURAS):
        cuadro = aura_cuadros[(int(t * CUADROS_POR_SEG_AURA) + i) % len(aura_cuadros)]
        # Cada aura va desfasada: cuando una está grande, la otra está pequeña
        fase = i * 2 * math.pi / CANTIDAD_AURAS
        pulso = (math.sin(t * PULSOS_POR_SEG_AURA * 2 * math.pi + fase) + 1) / 2
        escala = ESCALA_AURA_MIN + (ESCALA_AURA_MAX - ESCALA_AURA_MIN) * pulso
        lado = int(cuadro.get_width() * escala)
        imagen = pygame.transform.scale(cuadro, (lado, lado))
        # Giro: las auras pares giran en un sentido y las impares en el otro
        sentido = 1 if i % 2 == 0 else -1
        angulo = sentido * t * VUELTAS_POR_SEG_AURA * 360 + i * 45
        imagen = pygame.transform.rotate(imagen, angulo)
        screen.blit(imagen, imagen.get_rect(center=(centro_x, centro_y)))

    cuadro = dragon_cuadros[int(t * CUADROS_POR_SEG_DRAGON) % len(dragon_cuadros)]
    screen.blit(cuadro, game_logic.POS_DRAGON)


# Dibuja un jugador con su etiqueta encima ("J1", "J2"...). Mientras es
# invulnerable (iframes) parpadea para que se note que recibió un golpe.
def dibujar_jugador(imagen, x, y, iframes, etiqueta):
    if iframes > 0 and int(iframes * 10) % 2 == 0:
        return
    screen.blit(imagen, (x, y))
    if etiqueta != "":
        texto_centrado(etiqueta, fuenteabajo, (x + imagen.get_width() / 2, y - 8))


# Dibuja los 3 corazones de un jugador (llenos o vacíos) y su nombre debajo.
def dibujar_vidas(vida, x, nombre):
    for i in range(3):
        if i < vida:
            screen.blit(heart, (x + i * 50, 10))
        else:
            screen.blit(emptyheart, (x + i * 50, 10))
    if nombre != "":
        screen.blit(render_texto(nombre, fuenteabajo), (x, 62))


# Dibuja un frame completo de la partida a partir de su estado: dragón, balas,
# jugadores (animados), vidas de cada uno y el tiempo arriba al centro.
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


# -----------------------------------------------------------------------------
# 10. CONTROLES DEL TECLADO
# -----------------------------------------------------------------------------
# Lee las teclas presionadas y devuelve hacia dónde quiere moverse el jugador.
# usar_wasd / usar_flechas eligen qué teclas cuentan (en VS, J1 usa WASD y J2
# las flechas; en solitario y en LAN sirven las dos).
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


# -----------------------------------------------------------------------------
# 11. MEZCLA DE LA MÚSICA ENTRE ESCENAS
# -----------------------------------------------------------------------------
# Suaviza un valor de 0 a 1 para que los fundidos de volumen empiecen y
# terminen despacio, sin cortes bruscos.
def suavizar(valor):
    return valor * valor * (3 - 2 * valor)


# Cada frame sube poco a poco el volumen de la canción que corresponde a la
# escena actual y baja el de las demás (cada fundido dura 1 segundo).
def actualizar_musica(dt):
    paso = dt  # en 1 segundo la mezcla pasa de 0 a 1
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


# Empieza a sonar (en silencio, luego sube con el fundido) la canción de
# ganar o de perder al terminar una partida LAN.
def iniciar_musica_resultado(tipo):
    if tipo == "ganar":
        app["mezcla_ganar"] = 0.0
        canal_ganar.play(musicaganar, loops=-1)
        canal_ganar.set_volume(0.0)
    elif tipo == "perder":
        app["mezcla_perder"] = 0.0
        canal_perder.play(musicaperder, loops=-1)
        canal_perder.set_volume(0.0)


# -----------------------------------------------------------------------------
# 12. ESCENAS DEL MENÚ
#     Cada escena dibuja su pantalla y revisa los clics y teclas (eventos).
# -----------------------------------------------------------------------------
# Pantalla principal: título, mejor puntuación y botones Play, Shop, Exit,
# información y volumen.
def escena_menu(eventos):
    texto = f"Mejor Puntuación: {app['mejorpuntuacion']}"
    screen.blit(render_texto(texto, fuentetitulo), (950, 10))
    # Título centrado arriba, sobre el cielo negro del fondo
    screen.blit(titulo, titulo.get_rect(midtop=(ANCHO // 2, TITULO_Y)))
    play_rect = button(img_play, 5, 520, BOTONES_Y)
    shop_rect = button(img_shop, 5, 520, BOTONES_Y + 100)
    exit_rect = button(img_exit, 5, 520, BOTONES_Y + 200)
    info_rect = button(img_info, 3, 5, 5)
    config_rect = button(img_config, 2.9, 55, 7)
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


# Pantalla de modos de juego: Un jugador, VS (dos en este PC) o LAN.
def escena_modos(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado("Elige un modo de juego", fuentemodos, (600, 130))
    # Botones dentro de la puerta del fondo (el arco empieza en y = 210)
    single_rect = button(img_play, 5, 520, MODOS_Y)
    vs_rect = button(img_vs, 5, 520, MODOS_Y + 100)
    lan_rect = button(img_lan, 5, 520, MODOS_Y + 200)
    # Descripciones a la derecha de cada botón
    x_texto = 520 + img_play.get_width() * 5 + 25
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


# Tienda: muestra el personaje del Jugador 1 sobre el pergamino; con las
# flechas izquierda/derecha cambia la cara y con arriba/abajo el color.
def escena_tienda(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    personaje = armar_personaje(app["facen"], app["colorn"], TIENDA_ESCALA)
    screen.blit(personaje, personaje.get_rect(center=TIENDA_CENTRO))
    # Flechas separadas 8 px del personaje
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
            elif ev.key == pygame.K_ESCAPE:
                app["escena"] = "menu"


# Escribe en pantalla los textos de información (título y texto de cada
# sección del diccionario "datos"), uno debajo del otro.
def mostrar_informacion(datos):
    y = 10
    for titulo_seccion, texto in datos.items():
        texto_centrado(titulo_seccion, fuentetitulo, (600, y + 20))
        texto_centrado(texto, fuenteabajo, (600, y + 65))
        y += 90


# Pantalla de información del juego (los textos están en escenas.py).
def escena_info(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    mostrar_informacion(escenas.informacion)
    for ev in eventos:
        if clic(ev) and menu_rect.collidepoint(ev.pos):
            app["escena"] = "menu"


# Dibuja una barra de volumen con su nombre arriba, la parte llena en morado,
# el círculo para arrastrar y el porcentaje debajo.
def dibujar_slider(rect, volumen, nombre):
    texto_centrado(nombre, fuenteseleccion, (rect.centerx, rect.centery - 45))
    pygame.draw.rect(screen, (150, 150, 150), rect, border_radius=8)
    ancho = int(rect.width * volumen)
    pygame.draw.rect(
        screen, (100, 50, 255), (rect.x, rect.y, ancho, rect.height), border_radius=8
    )
    # Borde negro para que la barra se distinga sobre el fondo de ladrillos
    pygame.draw.rect(screen, (0, 0, 0), rect, 3, border_radius=8)
    pygame.draw.circle(screen, (0, 0, 0), (rect.x + ancho, rect.centery), 18)
    texto_centrado(
        f"{int(volumen * 100)}%", fuentedescripcion, (rect.centerx, rect.centery + 42)
    )


# Convierte la posición x del mouse en un volumen de 0.0 a 1.0 según dónde
# está sobre la barra.
def actualizar_slider(rect, mouse_x):
    x_limitado = max(rect.left, min(mouse_x, rect.right))
    return (x_limitado - rect.left) / rect.width


# Pantalla de volumen: 3 barras (general, música y efectos) que se cambian
# haciendo clic y arrastrando.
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


# -----------------------------------------------------------------------------
# 13. MODO LOCAL (1 jugador y VS en el mismo PC)
# -----------------------------------------------------------------------------
# Dibuja a un jugador en la pantalla de selección del VS: su nombre arriba,
# el personaje con las flechitas alrededor y los controles debajo.
def dibujar_selector(imagen, nombre, controles, centro_x):
    centro_y = SELECCION_CENTRO_Y
    texto_centrado(nombre, fuentetitulo, (centro_x, 105))
    screen.blit(imagen, imagen.get_rect(center=(centro_x, centro_y)))
    # Flechas separadas 8 px del personaje, igual que en la tienda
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


# Pantalla para elegir skins antes del VS: J1 cambia con W/A/S/D y J2 con
# las flechas. Play o ENTER empiezan la partida.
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


# Crea una partida nueva en este PC ("single" = 1 jugador, "vs" = 2
# jugadores) con las skins elegidas, y pasa a la escena de juego.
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


# Partida local: lee el teclado, avanza la partida con game_logic, la dibuja
# y, cuando alguien pierde todas sus vidas, pasa a la pantalla de resultado.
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


# -----------------------------------------------------------------------------
# 14. FIN DE LA PARTIDA (resultado y revancha, para todos los modos)
# -----------------------------------------------------------------------------
# Prepara los datos de la pantalla de resultado: el mensaje (fin del juego,
# empate, quién ganó...), qué personaje(s) mostrar, la duración y la música.
# mi_id solo se usa en LAN para saber si este jugador ganó o perdió.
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


# Pide jugar otra vez: en LAN avisa al servidor (y espera al rival); en
# local empieza una partida nueva del mismo modo.
def pedir_revancha():
    if app["resultado"]["modo"] == "lan":
        if not app["esperando_revancha"]:
            app["esperando_revancha"] = True
            client.pedir_revancha()
    else:
        iniciar_local(app["resultado"]["modo"])


# Cierra cualquier conexión LAN abierta y vuelve a la pantalla principal.
def volver_al_menu():
    salir_lan()
    app["escena"] = "menu"


# Pantalla de fin de partida: mensaje, personaje(s) centrados, duración,
# mejor puntuación (en solitario) y botón Play para la revancha.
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

    # En LAN: si se cae la conexión vuelve al menú LAN, y si el servidor
    # empezó la revancha pasa directo a la partida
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


# -----------------------------------------------------------------------------
# 15. MODO LAN
#     El anfitrión es servidor y cliente a la vez: abre el servidor y se
#     conecta a sí mismo (127.0.0.1). El otro jugador se conecta por su IP.
# -----------------------------------------------------------------------------
# Cierra la conexión del cliente y, si este PC era anfitrión, el servidor.
def salir_lan():
    client.cerrar_cliente()
    server.detener_servidor()
    app["es_host"] = False
    app["esperando_revancha"] = False


# Botón "Crear partida": abre el servidor en este PC y se conecta a él.
# Si el puerto está ocupado muestra un mensaje de error.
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


# Botón "Unirse": se conecta a la IP escrita en la caja. Acepta también
# "IP:puerto" por si el anfitrión usa otro puerto.
def unirse_partida_lan():
    texto = app["ip_texto"].strip()
    if texto == "":
        app["mensaje_lan"] = "Escribe la IP del anfitrión"
        return
    ip = texto
    puerto = server.PUERTO
    if ":" in texto:
        ip, _, texto_puerto = texto.rpartition(":")
        try:
            puerto = int(texto_puerto)
        except ValueError:
            app["mensaje_lan"] = "Puerto inválido"
            return
    salir_lan()
    client.conectar(ip, puerto, app["facen"], app["colorn"])
    app["mensaje_lan"] = ""
    app["escena"] = "lan_espera"


# Pantalla "Modo LAN": botón Crear partida, caja para escribir la IP del
# anfitrión, botón Unirse y el personaje del jugador a la derecha.
def escena_lan_menu(eventos):
    menu_rect = button(img_menu, 5, 5, 5)
    texto_centrado("Modo LAN", fuentegrande, (600, 110))
    # Botones centrados en x; todo desde "Crear partida" hacia abajo se ubica
    # respecto a LAN_Y, que deja el botón al nivel de la puerta del fondo
    ancho_boton = img_crear.get_width() * LAN_BOTON_ESCALA
    x_boton = ANCHO // 2 - ancho_boton // 2
    y = LAN_Y
    crear_rect = button(img_crear, LAN_BOTON_ESCALA, x_boton, y)
    texto_centrado("Únete a una partida", fuentetitulo, (600, y + 105))
    texto_centrado("IP del anfitrión (ej. 192.168.1.20)", fuenteabajo, (600, y + 135))
    # Caja de texto de la IP con cursor que parpadea cada medio segundo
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
    # Personaje del jugador a la derecha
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
                # Solo se aceptan letras, números, puntos, ":" y "-"
                if ev.unicode.isalnum() or ev.unicode in ".:-":
                    app["ip_texto"] += ev.unicode


# Pantalla de espera: el anfitrión ve su IP para que el otro se una; el
# invitado ve que ya está conectado. Pasa a la partida cuando el servidor
# empieza la cuenta atrás, o vuelve al menú LAN si se pierde la conexión.
def escena_lan_espera(eventos):
    if client.cli["error"] != "" or client.cli["desconectado"]:
        app["mensaje_lan"] = client.cli["error"] or "Se perdió la conexión"
        salir_lan()
        app["escena"] = "lan_menu"
        return
    if client.cli["fase"] in ("cuenta", "jugando"):
        app["escena"] = "lan_juego"
        return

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


# Partida LAN: envía al servidor las teclas de este jugador y dibuja el
# estado que manda el servidor (cuenta atrás incluida). Al terminar pasa a la
# pantalla de resultado con la música de ganar o perder.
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


# -----------------------------------------------------------------------------
# 16. BUCLE PRINCIPAL
# -----------------------------------------------------------------------------
# Qué función dibuja y maneja cada escena
ESCENAS = {
    "menu": escena_menu,
    "modos": escena_modos,
    "tienda": escena_tienda,
    "info": escena_info,
    "config": escena_config,
    "seleccion": escena_seleccion,
    "juego": escena_juego,
    "resultado": escena_resultado,
    "lan_menu": escena_lan_menu,
    "lan_espera": escena_lan_espera,
    "lan_juego": escena_lan_juego,
}


# Bucle del juego, se repite 60 veces por segundo: lee los eventos, atiende
# la red (servidor y cliente), ajusta la música, dibuja el fondo y la escena
# actual, y muestra el resultado en pantalla. Al salir cierra todo.
def main():
    reloj = pygame.time.Clock()
    while app["running"]:
        # dt máximo de 0.1 s para que un tirón no haga saltar a los personajes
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
        ESCENAS[escena](eventos)

        pygame.display.flip()
    salir_lan()
    pygame.quit()


main()
