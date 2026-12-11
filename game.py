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
icon = cargar("sprites/icon.png")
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
img_single = cargar_opcional("sprites/singleplayer.png")
if img_single is None:
    img_single = img_play
img_lan = cargar("sprites/lan.png", False)

total_caras = len([f for f in os.listdir("sprites/skin/caras") if f[:-4].isdigit()])

disparo = escalar(disparo, 2)
dragon = escalar(dragon, 7)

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

sliders = {
    "General": pygame.Rect(400, 180, 400, 10),
    "Musica": pygame.Rect(400, 280, 400, 10),
    "Sonidos": pygame.Rect(400, 380, 400, 10),
}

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


def texto_centrado(texto, fuente, centro, color=(0, 0, 0)):
    render = fuente.render(texto, True, color)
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
    texto_centrado(nombre, fuentetitulo, (600, rect.y - 30))
    pygame.draw.rect(screen, (150, 150, 150), rect, border_radius=5)
    ancho = int(rect.width * volumen)
    pygame.draw.rect(
        screen, (100, 50, 255), (rect.x, rect.y, ancho, rect.height), border_radius=5
    )
    pygame.draw.circle(screen, (0, 0, 0), (rect.x + ancho, rect.centery), 12)
    texto_centrado(f"{int(volumen * 100)}%", fuenteabajo, (600, rect.y + 30))


def actualizar_slider(rect, mouse_x):
    x_limitado = max(rect.left, min(mouse_x, rect.right))
    return (x_limitado - rect.left) / rect.width


def dibujar_selector(imagen, nombre, controles, centro_x):
    gris = (120, 120, 120)
    texto_centrado(nombre, fuentetitulo, (centro_x, 120))
    screen.blit(imagen, imagen.get_rect(center=(centro_x, 260)))
    pygame.draw.polygon(
        screen, gris, [(centro_x, 155), (centro_x - 12, 170), (centro_x + 12, 170)]
    )
    pygame.draw.polygon(
        screen, gris, [(centro_x, 365), (centro_x - 12, 350), (centro_x + 12, 350)]
    )
    pygame.draw.polygon(
        screen,
        gris,
        [(centro_x - 115, 260), (centro_x - 100, 248), (centro_x - 100, 272)],
    )
    pygame.draw.polygon(
        screen,
        gris,
        [(centro_x + 115, 260), (centro_x + 100, 248), (centro_x + 100, 272)],
    )
    for i in range(len(controles)):
        texto_centrado(controles[i], fuenteabajo, (centro_x, 395 + i * 22))


def dibujar_vidas(vida, x, nombre):
    for i in range(3):
        if i < vida:
            screen.blit(heart, (x + i * 50, 10))
        else:
            screen.blit(emptyheart, (x + i * 50, 10))
    if nombre != "":
        screen.blit(fuenteabajo.render(nombre, True, (0, 0, 0)), (x, 62))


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
    screen.blit(fuentetitulo.render(texto, True, (0, 0, 0)), (950, 10))
    play_rect = button(img_play, 5, 520, 100)
    shop_rect = button(img_shop, 5, 520, 200)
    exit_rect = button(img_exit, 5, 520, 300)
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
    texto_centrado("Elige un modo de juego", fuentetitulo, (600, 60))
    single_rect = button(img_single, 5, 520, 100)
    vs_rect = button(img_vs, 5, 520, 200)
    lan_rect = button(img_lan, 5, 520, 300)
    x_texto = 520 + BTN_W + 25
    rects = [single_rect, vs_rect, lan_rect]
    textos = [
        "Singleplayer: un jugador",
        "VS: dos jugadores en este PC",
        "LAN: dos jugadores en red (por IP)",
    ]
    for i in range(3):
        render = fuenteabajo.render(textos[i], True, (0, 0, 0))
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
    screen.blit(armar_personaje(app["facen"], app["colorn"], 10), (520, 200))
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
                if rect.inflate(20, 20).collidepoint(ev.pos):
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
    texto_centrado("Elijan sus personajes", fuentetitulo, (600, 45))
    texto_centrado("VS", fuentegrande, (600, 260))
    dibujar_selector(
        armar_personaje(app["facen"], app["colorn"], 10),
        "Jugador 1",
        ["W/S: color", "A/D: cara"],
        300,
    )
    dibujar_selector(
        armar_personaje(app["facen2"], app["colorn2"], 10),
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
        previews = [armar_personaje(app["facen"], app["colorn"], 10)]
        if app["modo"] == "vs":
            previews.append(armar_personaje(app["facen2"], app["colorn2"], 10))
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
    texto_centrado(r["mensaje"], fuentegrande, (600, 90))
    espacio = 220
    inicio = 600 - espacio * (len(r["imagenes"]) - 1) / 2
    for i in range(len(r["imagenes"])):
        imagen = r["imagenes"][i]
        screen.blit(imagen, imagen.get_rect(center=(inicio + i * espacio, 250)))
    texto_centrado(f"Duracion de la partida: {r['tiempo']} s", fuentetitulo, (600, 370))
    if r["modo"] == "single":
        texto_centrado(
            f"Mejor puntuación: {app['mejorpuntuacion']}", fuentetitulo, (600, 395)
        )
    revancha_rect = button(img_play, 5, 520, 420)

    if r["modo"] == "lan":
        if client.cli["error"] != "" or client.cli["desconectado"]:
            app["mensaje_lan"] = client.cli["error"] or "El otro jugador se desconectó"
            salir_lan()
            app["escena"] = "lan_menu"
            return
        if app["esperando_revancha"]:
            texto_centrado("Esperando al rival...", fuentetitulo, (600, 410))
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
    texto_centrado("Modo LAN", fuentegrande, (600, 60))
    crear_rect = boton_texto("Crear partida", pygame.Rect(450, 120, 300, 60))
    texto_centrado("o únete a la partida de otro jugador", fuentetitulo, (600, 225))
    texto_centrado("IP del anfitrión (ej. 192.168.1.20)", fuenteabajo, (600, 258))
    caja = pygame.Rect(450, 275, 300, 45)
    pygame.draw.rect(screen, (255, 255, 255), caja)
    pygame.draw.rect(screen, (0, 0, 0), caja, 2)
    cursor = ""
    if (pygame.time.get_ticks() // 500) % 2 == 0:
        cursor = "|"
    texto_ip = fuentetitulo.render(app["ip_texto"] + cursor, True, (0, 0, 0))
    screen.blit(texto_ip, (caja.x + 10, caja.y + 14))
    unirse_rect = boton_texto("Unirse", pygame.Rect(450, 345, 300, 60))
    if app["mensaje_lan"] != "":
        texto_centrado(app["mensaje_lan"], fuentetitulo, (600, 440), (200, 30, 30))
    personaje = armar_personaje(app["facen"], app["colorn"], 5)
    screen.blit(personaje, personaje.get_rect(center=(1000, 250)))
    texto_centrado("Tu personaje", fuentetitulo, (1000, 330))
    texto_centrado("(cámbialo en la tienda)", fuenteabajo, (1000, 352))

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

    cancelar_rect = boton_texto("Cancelar", pygame.Rect(450, 460, 300, 60))
    if app["es_host"]:
        texto_centrado("Esperando al otro jugador...", fuentegrande, (600, 150))
        texto_centrado("Dile que se una con esta IP:", fuentetitulo, (600, 260))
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
            previews.append(armar_personaje(cara, color, 10))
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
        screen.fill((255, 255, 255))

        escena = app["escena"]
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
