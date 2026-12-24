import math
import pygame
from constantes import HEIGHT, LAVA_BORDER, ROCK_COOLDOWN_FRAMES, WIDTH
from gorro_navidad import dibujar_gorro_navidad
from terreno import draw_dashed_line, resolver_colision_circulo_rects


def crear_jugador():
    return {
        "x": 115.0,
        "y": 280.0,
        "vx": 0.0,
        "vy": 0.0,
        "r": 28,
        "speed": 2.95,
        "hp": 100.0,
        "max_hp": 100.0,
        "cooldown": 0,
        "invuln": 0,
        "aim_angle": 0.0,
        "throw_anim": 0,
        "bag_shake": 0,
        "walk_phase": 0.0,
        "facing": 1,
    }


def mover_jugador(player, keys, mouse_pos, obstacles=()):
    dx = dy = 0.0
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        dy -= 1
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        dy += 1
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        dx -= 1
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        dx += 1

    prev_x, prev_y = player["x"], player["y"]
    if dx or dy:
        length = math.hypot(dx, dy)
        player["x"] += (dx / length) * player["speed"]
        player["y"] += (dy / length) * player["speed"]
        player["walk_phase"] += 0.22

    player["x"] = max(player["r"] + 12, min(WIDTH - player["r"] - 12, player["x"]))
    player["y"] = max(player["r"] + 12, min(HEIGHT - player["r"] - 12, player["y"]))
    if obstacles:
        resolver_colision_circulo_rects(player, obstacles)

    player["vx"] = player["x"] - prev_x
    player["vy"] = player["y"] - prev_y
    player["aim_angle"] = math.atan2(mouse_pos[1] - player["y"], mouse_pos[0] - player["x"])
    player["facing"] = -1 if math.cos(player["aim_angle"]) < -0.15 else 1

    for k in ("cooldown", "invuln", "throw_anim", "bag_shake"):
        if player[k] > 0:
            player[k] -= 1


def jugador_en_lava(player):
    margin = LAVA_BORDER - player["r"] * 0.35
    return (
        player["x"] < margin
        or player["x"] > WIDTH - margin
        or player["y"] < margin
        or player["y"] > HEIGHT - margin
    )


def dibujar_barra_vida(target, player, font_bar):
    ratio = max(0.0, min(1.0, player["hp"] / player["max_hp"]))
    x, y, w, h = 18, 54, 240, 24
    pygame.draw.rect(target, (13, 17, 23), (x - 2, y - 2, w + 4, h + 4))
    color = (63, 185, 80) if ratio > 0.5 else (210, 153, 34) if ratio > 0.25 else (248, 81, 73)
    pygame.draw.rect(target, color, (x, y, int(w * ratio), h))
    pygame.draw.rect(target, (230, 237, 243), (x, y, w, h), 2)
    txt = font_bar.render(f"GIGANTE HP: {int(player['hp'])} / {int(player['max_hp'])}", True, (255, 255, 255))
    target.blit(txt, (x + 10, y + 4))


def dibujar_gigante(target, player, chained, phase, time):
    cx, cy = int(player["x"]), int(player["y"])

    shadow = pygame.Surface((76, 30), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 90), (0, 0, 76, 30))
    target.blit(shadow, (cx - 38, cy + player["r"] - 6))

    if player["cooldown"] > 0 and phase != "won":
        ratio = 1.0 - player["cooldown"] / ROCK_COOLDOWN_FRAMES
        pygame.draw.rect(target, (13, 17, 23), (cx - 26, cy + player["r"] + 16, 52, 6))
        pygame.draw.rect(target, (88, 166, 255), (cx - 26, cy + player["r"] + 16, int(52 * ratio), 6))

    shake = math.sin(time * 1.4) * 3 if player["bag_shake"] > 0 else 0
    pygame.draw.ellipse(target, (124, 83, 41), (cx - 35 + shake, cy - 3, 26, 30))
    pygame.draw.ellipse(target, (210, 153, 34), (cx - 35 + shake, cy - 3, 26, 30), 2)

    body_col = (255, 166, 87) if player["invuln"] > 0 else (75, 101, 132)
    arm_col = (255, 166, 87) if player["invuln"] > 0 else (91, 122, 157)

    swing = math.sin(player["walk_phase"]) * 4
    pygame.draw.line(target, body_col, (cx - 18, cy - 2), (cx - 32, cy + 16 + swing), 11)

    kick = -0.45 if player["throw_anim"] > 0 else 0
    ang = player["aim_angle"] + kick
    hand_x = cx + math.cos(ang) * 34
    hand_y = cy + math.sin(ang) * 34
    pygame.draw.line(target, arm_col, (cx + math.cos(ang) * 10, cy + math.sin(ang) * 10), (hand_x, hand_y), 12)
    rock_col = (90, 98, 106) if player["cooldown"] > 0 else (158, 167, 179)
    pygame.draw.circle(target, rock_col, (int(cx + math.cos(ang) * 36), int(cy + math.sin(ang) * 36)), 7)

    pygame.draw.ellipse(target, body_col, (cx - 24, cy - 23, 48, 54))
    border_col = (139, 148, 158) if chained else (63, 185, 80)
    pygame.draw.ellipse(target, border_col, (cx - 24, cy - 23, 48, 54), 3 if chained else 2)

    pygame.draw.circle(target, (92, 122, 153), (cx, cy - 23), 14)
    pygame.draw.circle(target, (36, 52, 71), (cx, cy - 23), 14, 2)
    pygame.draw.line(target, (13, 17, 23), (cx - 8, cy - 27), (cx - 2, cy - 24), 2)
    pygame.draw.line(target, (13, 17, 23), (cx + 8, cy - 27), (cx + 2, cy - 24), 2)
    pygame.draw.rect(target, (255, 255, 255), (cx - 6, cy - 24, 3, 3))
    pygame.draw.rect(target, (255, 255, 255), (cx + 3, cy - 24, 3, 3))

    dibujar_gorro_navidad(
        target=target,
        cx=cx,
        head_top_y=cy - 36,
        scale=0.95,
    )

    if chained:
        draw_dashed_line(target, (208, 215, 222), (cx - 20, cy - 6), (cx + 20, cy + 14), 5, 3, 3)
        draw_dashed_line(target, (208, 215, 222), (cx + 20, cy - 6), (cx - 20, cy + 14), 5, 3, 3)