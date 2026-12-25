import math
import pygame

from constantes import (
    CRATE_LAYOUT,
    HEIGHT,
    LAVA_BORDER,
    SEARCH_OBSTACLE_LAYOUT,
    WIDTH,
)

PILLAR_LAYOUT = [
    (210, 260, 62, 62),
    (430, 515, 68, 56),
    (765, 195, 68, 56),
    (995, 440, 62, 62),
]


def draw_dashed_line(surface, color, start, end, dash_len=6, gap_len=5, width=2):
    x1, y1 = start
    x2, y2 = end
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        seg_end = min(pos + dash_len, dist)
        p1 = (x1 + ux * pos, y1 + uy * pos)
        p2 = (x1 + ux * seg_end, y1 + uy * seg_end)
        pygame.draw.line(surface, color, p1, p2, width)
        pos += dash_len + gap_len


def draw_rotated_rect(
    surface, color, center, size, angle, border_color=None, border_width=1
):
    w, h = size
    local_pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = center
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in local_pts]
    pygame.draw.polygon(surface, color, pts)
    if border_color:
        pygame.draw.polygon(surface, border_color, pts, border_width)


def crear_pilares():
    return [
        {"x": x, "y": y, "w": w, "h": h, "hp": 3, "max_hp": 3, "cracked": False}
        for x, y, w, h in PILLAR_LAYOUT
    ]


def crear_obstaculos_busqueda():
    return [
        {"x": x, "y": y, "w": w, "h": h, "kind": "rock_wall"}
        for x, y, w, h in SEARCH_OBSTACLE_LAYOUT
    ]


def crear_cajas(phone_crate_index):
    return [
        {"x": x, "y": y, "w": 48, "h": 48, "hp": 2, "has_phone": i == phone_crate_index}
        for i, (x, y) in enumerate(CRATE_LAYOUT)
    ]


def punto_en_obstaculos(x, y, radius=0.0, obstacles=()):
    for obs in obstacles:
        half_w = obs["w"] / 2 + radius
        half_h = obs["h"] / 2 + radius
        if (obs["x"] - half_w) <= x <= (obs["x"] + half_w) and (
            obs["y"] - half_h
        ) <= y <= (obs["y"] + half_h):
            return obs
    return None


def resolver_colision_circulo_rects(entity, rects, push_margin=0.0):
    r = entity["r"] + push_margin
    collided = False
    for rect in rects:
        half_w = rect["w"] / 2
        half_h = rect["h"] / 2
        closest_x = max(rect["x"] - half_w, min(entity["x"], rect["x"] + half_w))
        closest_y = max(rect["y"] - half_h, min(entity["y"], rect["y"] + half_h))
        dx = entity["x"] - closest_x
        dy = entity["y"] - closest_y
        dist_sq = dx * dx + dy * dy

        if dist_sq < r * r:
            collided = True
            dist = math.sqrt(dist_sq)
            if dist > 1e-5:
                overlap = r - dist
                entity["x"] += (dx / dist) * overlap
                entity["y"] += (dy / dist) * overlap
            else:
                pen_x = half_w - abs(entity["x"] - rect["x"])
                pen_y = half_h - abs(entity["y"] - rect["y"])
                if pen_x < pen_y:
                    sign = 1.0 if entity["x"] >= rect["x"] else -1.0
                    entity["x"] = rect["x"] + sign * (half_w + r)
                else:
                    sign = 1.0 if entity["y"] >= rect["y"] else -1.0
                    entity["y"] = rect["y"] + sign * (half_h + r)
    return collided


def dibujar_suelo(target):
    target.fill((25, 33, 29))


def dibujar_obstaculos_busqueda(target, obstacles):
    for obs in obstacles:
        rect = pygame.Rect(
            int(obs["x"] - obs["w"] / 2),
            int(obs["y"] - obs["h"] / 2),
            obs["w"],
            obs["h"],
        )
        pygame.draw.rect(target, (56, 62, 68), rect)


def dibujar_pilares(target, pillars):
    for pl in pillars:
        cx, cy = int(pl["x"]), int(pl["y"])
        w, h = int(pl["w"]), int(pl["h"])
        rect = pygame.Rect(cx - w // 2, cy - h // 2, w, h)

        pygame.draw.rect(target, (68, 76, 84), rect)

        hp = pl.get("hp", 3)
        max_hp = pl.get("max_hp", 3)
        damaged = hp < max_hp

        border_col = (210, 153, 34) if damaged else (125, 136, 148)
        pygame.draw.rect(target, border_col, rect, 2)

        if damaged or pl.get("cracked"):
            crack_col = (28, 32, 36)
            pts_1 = [
                (rect.left + 6, rect.top + 5),
                (cx - 4, cy - 3),
                (cx + 5, cy + 6),
                (rect.right - 7, rect.bottom - 6),
            ]
            pygame.draw.lines(target, crack_col, False, pts_1, 2)

            if hp <= 1:
                pts_2 = [
                    (rect.right - 6, rect.top + 7),
                    (cx + 4, cy - 5),
                    (rect.left + 9, rect.bottom - 8),
                ]
                pygame.draw.lines(target, crack_col, False, pts_2, 2)


def dibujar_escombros(target, debris):
    for d in debris:
        rect = pygame.Rect(
            int(d["x"] - d["w"] / 2),
            int(d["y"] - d["h"] / 2),
            d["w"],
            d["h"],
        )
        pygame.draw.rect(target, (44, 49, 54), rect)


def dibujar_destellos_polvo(target, dust_flashes):
    return


def dibujar_lava_bordes(target, time, lava_flash_timer):
    base_col = (205, 58, 16)
    edge_col = (240, 165, 45)
    rects = [
        (0, 0, WIDTH, LAVA_BORDER),
        (0, HEIGHT - LAVA_BORDER, WIDTH, LAVA_BORDER),
        (0, 0, LAVA_BORDER, HEIGHT),
        (WIDTH - LAVA_BORDER, 0, LAVA_BORDER, HEIGHT),
    ]
    for r in rects:
        pygame.draw.rect(target, base_col, r)
    inner = pygame.Rect(
        LAVA_BORDER, LAVA_BORDER, WIDTH - LAVA_BORDER * 2, HEIGHT - LAVA_BORDER * 2
    )
    pygame.draw.rect(target, edge_col, inner, 2)


def dibujar_ondas(target, shockwaves):
    return


def dibujar_cajas(target, crates):
    for c in crates:
        rect = pygame.Rect(
            int(c["x"] - c["w"] / 2), int(c["y"] - c["h"] / 2), c["w"], c["h"]
        )
        pygame.draw.rect(target, (139, 90, 43), rect)
        pygame.draw.rect(target, (210, 153, 34), rect, 2)


def dibujar_celular(target, pos, time, font_bot):
    px, py = int(pos[0]), int(pos[1])
    pygame.draw.rect(target, (31, 111, 235), (px - 11, py - 17, 22, 34))
    pygame.draw.rect(target, (121, 192, 255), (px - 11, py - 17, 22, 34), 2)
    tag = font_bot.render("CEL", True, (165, 214, 255))
    target.blit(tag, (px - 11, py - 31))