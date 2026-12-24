import math
import pygame
from constantes import HEIGHT, ROCK_COOLDOWN_FRAMES, WIDTH
from gorro_navidad import dibujar_gorro_navidad


def get_menu_buttons():
    play_rect = pygame.Rect(WIDTH // 2 - 115, 315, 230, 56)
    return [("play", "JUGAR", play_rect, (35, 134, 54))]


def get_pause_buttons():
    bx = WIDTH // 2 - 125
    bw, bh, gap = 250, 50, 16
    start_y = 205
    return [
        ("continue", "CONTINUAR", pygame.Rect(bx, start_y, bw, bh), (35, 134, 54)),
        ("restart", "REINICIAR", pygame.Rect(bx, start_y + (bh + gap), bw, bh), (158, 106, 3)),
        ("exit", "SALIR", pygame.Rect(bx, start_y + (bh + gap) * 2, bw, bh), (182, 35, 54)),
    ]


def draw_crosshair(screen, phase, cooldown, mouse_pos):
    if phase not in ("playing", "boss", "pickup"):
        return
    mx, my = int(mouse_pos[0]), int(mouse_pos[1])
    ready = cooldown == 0
    col = (88, 166, 255) if ready else (139, 148, 158)
    r_outer = 14 if ready else 11

    pygame.draw.circle(screen, col, (mx, my), r_outer, 2)
    pygame.draw.circle(screen, (255, 255, 255), (mx, my), 2)

    gap, arm = 6, 20
    pygame.draw.line(screen, col, (mx - arm, my), (mx - gap, my), 2)
    pygame.draw.line(screen, col, (mx + gap, my), (mx + arm, my), 2)
    pygame.draw.line(screen, col, (mx, my - arm), (mx, my - gap), 2)
    pygame.draw.line(screen, col, (mx, my + gap), (mx, my + arm), 2)

    if not ready:
        progress = 1.0 - cooldown / ROCK_COOLDOWN_FRAMES
        end_ang = -math.pi / 2 + math.tau * progress
        pygame.draw.arc(screen, (63, 185, 80), (mx - 18, my - 18, 36, 36), -math.pi / 2, end_ang, 3)


def draw_start_menu(screen, fonts, mouse_pos):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((13, 17, 23, 230))
    screen.blit(overlay, (0, 0))

    card = pygame.Rect(70, 50, WIDTH - 140, HEIGHT - 100)
    pygame.draw.rect(screen, (22, 27, 34), card, border_radius=12)
    pygame.draw.rect(screen, (48, 54, 61), card, 2, border_radius=12)

    title = fonts["title"].render("GIGANTE DE LA MINA: BUSCANDO EL CELULAR", True, (88, 166, 255))
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 74))

    obj_title = fonts["sec"].render("OBJETIVO", True, (63, 185, 80))
    screen.blit(obj_title, (115, 138))
    for idx, line in enumerate((
        "Rompe cajas con piedras, sobrevive a guardias y mineros, encuentra el celular,",
        "derrota al Rey Zarek esquivando su salto y la lava, y recupera el teléfono.",
    )):
        screen.blit(fonts["body"].render(line, True, (230, 237, 243)), (115, 162 + idx * 22))

    his_title = fonts["sec"].render("HISTORIA", True, (255, 215, 0))
    screen.blit(his_title, (115, 218))
    for idx, line in enumerate((
        "Encadenado en lo profundo de la mina, un gigante solo quería volver a jugar",
        "contra bots. Cuando el Rey Zarek le quitó el celular, el gigante rompió",
        "todo a pedradas para recuperarlo... y volver a perder contra bots.",
    )):
        screen.blit(fonts["body"].render(line, True, (201, 209, 217)), (115, 242 + idx * 22))

    for _, label, rect, base_col in get_menu_buttons():
        hover = rect.collidepoint(mouse_pos)
        col = tuple(min(255, c + 24) for c in base_col) if hover else base_col
        pygame.draw.rect(screen, col, rect, border_radius=8)
        pygame.draw.rect(screen, (230, 237, 243), rect, 2, border_radius=8)
        txt = fonts["btn"].render(label, True, (255, 255, 255))
        screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    hint = fonts["msg"].render(
        "Controles: WASD / Flechas moverse · Clic izquierdo lanzar roca · P / ESC pausar · R reiniciar",
        True,
        (139, 148, 158),
    )
    screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 405))


def draw_pause_menu(screen, fonts, mouse_pos):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(WIDTH // 2 - 190, 110, 380, 335)
    pygame.draw.rect(screen, (22, 27, 34), panel, border_radius=12)
    pygame.draw.rect(screen, (88, 166, 255), panel, 2, border_radius=12)

    title = fonts["title"].render("PAUSA", True, (255, 255, 255))
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 134))

    for _, label, rect, base_col in get_pause_buttons():
        hover = rect.collidepoint(mouse_pos)
        col = tuple(min(255, c + 24) for c in base_col) if hover else base_col
        pygame.draw.rect(screen, col, rect, border_radius=8)
        pygame.draw.rect(screen, (230, 237, 243), rect, 2, border_radius=8)
        txt = fonts["btn"].render(label, True, (255, 255, 255))
        screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    sub = fonts["hud"].render("Pulsa P o ESC para volver al juego", True, (139, 148, 158))
    screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 405))


def draw_victory_scene(screen, fonts, time, win_time):
    t = time - win_time
    hop = abs(math.sin(t * 0.09)) * 16
    tap_l = math.sin(t * 0.35) * 6
    tap_r = math.cos(t * 0.35) * 6
    cx, cy = WIDTH // 2, HEIGHT // 2 + 45

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((13, 17, 23, 214))
    screen.blit(overlay, (0, 0))

    bots = [
        (cx - 230, cy + 20, (255, 123, 114), "BOT 1"),
        (cx + 230, cy + 20, (210, 153, 34), "BOT 2"),
    ]
    for bx, by, col, lbl in bots:
        b_hop = abs(math.sin(t * 0.07 + bx)) * 8
        y = int(by - b_hop)
        pygame.draw.circle(screen, col, (bx, y - 28), 12)
        pygame.draw.line(screen, col, (bx, y - 16), (bx, y + 18), 5)
        pygame.draw.line(screen, col, (bx - 14, y - 4), (bx + 14, y - 4), 5)
        pygame.draw.line(screen, col, (bx, y + 18), (bx - 10, y + 38), 5)
        pygame.draw.line(screen, col, (bx, y + 18), (bx + 10, y + 38), 5)
        txt = fonts["bot"].render(lbl, True, (201, 209, 217))
        screen.blit(txt, (bx - txt.get_width() // 2, y + 46))

    gy = int(cy - hop)
    pygame.draw.ellipse(screen, (0, 0, 0), (cx - 52, gy + 58, 104, 24))
    pygame.draw.ellipse(screen, (75, 101, 132), (cx - 38, gy - 30, 76, 88))
    pygame.draw.ellipse(screen, (63, 185, 80), (cx - 38, gy - 30, 76, 88), 4)
    pygame.draw.circle(screen, (92, 122, 153), (cx, gy - 38), 24)
    pygame.draw.circle(screen, (13, 17, 23), (cx - 8, gy - 42), 3)
    pygame.draw.circle(screen, (13, 17, 23), (cx + 8, gy - 42), 3)
    pygame.draw.arc(screen, (13, 17, 23), (cx - 11, gy - 40, 22, 16), math.pi + 0.2, math.tau - 0.2, 3)

    dibujar_gorro_navidad(
        target=screen,
        cx=cx,
        head_top_y=gy - 60,
        scale=1.45,
    )

    pygame.draw.rect(screen, (31, 111, 235), (cx + 26, int(gy + 16 + tap_r * 0.4), 15, 24))
    pygame.draw.rect(screen, (121, 192, 255), (cx + 26, int(gy + 16 + tap_r * 0.4), 15, 24), 2)

    pygame.draw.line(screen, (91, 122, 157), (cx - 28, gy + 6), (int(cx - 10 + tap_l), gy + 34), 13)
    pygame.draw.line(screen, (91, 122, 157), (cx + 28, gy + 6), (cx + 31, int(gy + 22 + tap_r * 0.4)), 13)

    pygame.draw.rect(screen, (22, 27, 34), (cx - 135, gy - 142, 270, 32))
    pygame.draw.rect(screen, (48, 54, 61), (cx - 135, gy - 142, 270, 32), 2)
    joke = fonts["bar"].render("Jugando contra bots... y aun así pierde", True, (255, 166, 87))
    screen.blit(joke, (cx - joke.get_width() // 2, gy - 133))

    title = fonts["title"].render("¡VICTORIA! CADENAS ROTAS", True, (63, 185, 80))
    sub = fonts["sub"].render("El gigante recuperó su celular y volvió a su partida de bots.", True, (230, 237, 243))
    screen.blit(title, (cx - title.get_width() // 2, 100))
    screen.blit(sub, (cx - sub.get_width() // 2, HEIGHT - 48))


def draw_loss_overlay(screen, fonts):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    screen.blit(overlay, (0, 0))
    title = fonts["title"].render("¡EL GIGANTE CAYÓ!", True, (248, 81, 73))
    sub = fonts["sub"].render("Presiona R para reiniciar otra ronda.", True, (230, 237, 243))
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 2 - 30))
    screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT // 2 + 18))