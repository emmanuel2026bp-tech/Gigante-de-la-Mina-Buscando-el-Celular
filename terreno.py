# terreno_3.py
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
    for x in range(0, WIDTH, 46):
        pygame.draw.line(target, (36, 46, 41), (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, 46):
        pygame.draw.line(target, (36, 46, 41), (0, y), (WIDTH, y), 1)
    pygame.draw.circle(target, (56, 58, 42), (WIDTH // 2, HEIGHT // 2), 92, 2)


def dibujar_obstaculos_busqueda(target, obstacles):
    for obs in obstacles:
        rect = pygame.Rect(
            int(obs["x"] - obs["w"] / 2),
            int(obs["y"] - obs["h"] / 2),
            obs["w"],
            obs["h"],
        )
        pygame.draw.rect(target, (12, 15, 14), rect.move(3, 5), border_radius=5)
        pygame.draw.rect(target, (56, 62, 68), rect, border_radius=5)
        pygame.draw.rect(target, (108, 118, 128), rect, 2, border_radius=5)
        pygame.draw.line(
            target,
            (42, 47, 52),
            (rect.left + 8, rect.centery),
            (rect.right - 8, rect.centery),
            2,
        )


def dibujar_pilares(target, pillars):
    for pl in pillars:
        rect = pygame.Rect(
            int(pl["x"] - pl["w"] / 2),
            int(pl["y"] - pl["h"] / 2),
            pl["w"],
            pl["h"],
        )
        shadow = rect.move(4, 6)
        pygame.draw.rect(target, (12, 16, 15), shadow, border_radius=6)
        pygame.draw.rect(target, (68, 76, 84), rect, border_radius=6)
        border_col = (
            (210, 153, 34)
            if pl.get("hp", 3) < pl.get("max_hp", 3)
            else (125, 136, 148)
        )
        pygame.draw.rect(target, border_col, rect, 2, border_radius=6)
        inner = rect.inflate(-14, -14)
        pygame.draw.rect(target, (52, 59, 66), inner, border_radius=4)

        if pl.get("hp", 3) < pl.get("max_hp", 3):
            pygame.draw.line(target, (20, 24, 28), rect.topleft, rect.center, 2)
            pygame.draw.line(
                target, (20, 24, 28), rect.center, (rect.right - 6, rect.top + 10), 2
            )
            if pl["hp"] <= 1:
                pygame.draw.line(
                    target, (248, 81, 73), rect.center, rect.bottomright, 2
                )


def dibujar_escombros(target, debris):
    for d in debris:
        rect = pygame.Rect(
            int(d["x"] - d["w"] / 2),
            int(d["y"] - d["h"] / 2),
            d["w"],
            d["h"],
        )
        pygame.draw.rect(target, (44, 49, 54), rect, border_radius=3)
        pygame.draw.rect(target, (96, 106, 118), rect, 1, border_radius=3)


def dibujar_destellos_polvo(target, dust_flashes):
    for df in dust_flashes:
        max_life = max(1, df["max_life"])
        progress = 1.0 - (df["life"] / max_life)
        radius = int(
            df["start_radius"] + (df["end_radius"] - df["start_radius"]) * progress
        )
        alpha = max(0, int(190 * (1.0 - progress)))
        surf = pygame.Surface((radius * 2 + 8, radius * 2 + 8), pygame.SRCALPHA)
        center = radius + 4
        pygame.draw.circle(surf, (176, 172, 164, alpha), (center, center), radius)
        pygame.draw.circle(
            surf,
            (220, 214, 200, int(alpha * 0.65)),
            (center, center),
            max(2, int(radius * 0.55)),
        )
        target.blit(surf, (int(df["x"]) - center, int(df["y"]) - center))


def dibujar_lava_bordes(target, time, lava_flash_timer):
    pulse = int(math.sin(time * 0.16) * 18)
    base_col = (214, 62, 18)
    glow_col = (255, max(80, min(200, 128 + pulse)), 24)
    edge_col = (255, 210, 66)

    rects = [
        (0, 0, WIDTH, LAVA_BORDER),
        (0, HEIGHT - LAVA_BORDER, WIDTH, LAVA_BORDER),
        (0, 0, LAVA_BORDER, HEIGHT),
        (WIDTH - LAVA_BORDER, 0, LAVA_BORDER, HEIGHT),
    ]
    for r in rects:
        pygame.draw.rect(target, base_col, r)

    for i in range(0, WIDTH, 36):
        off = int(math.sin(time * 0.12 + i * 0.08) * 6)
        pygame.draw.circle(target, glow_col, (i, LAVA_BORDER - 6 + off), 13)
        pygame.draw.circle(target, glow_col, (i, HEIGHT - LAVA_BORDER + 6 - off), 13)
    for j in range(0, HEIGHT, 36):
        off = int(math.cos(time * 0.12 + j * 0.08) * 6)
        pygame.draw.circle(target, glow_col, (LAVA_BORDER - 6 + off, j), 13)
        pygame.draw.circle(target, glow_col, (WIDTH - LAVA_BORDER + 6 - off, j), 13)

    strobe = 0.5 + 0.5 * math.sin(time * 0.45)
    boost = (lava_flash_timer / 18.0) * 110 if lava_flash_timer > 0 else 0.0
    red_alpha = int(min(220, 45 + strobe * 95 + boost))
    flash_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for r in rects:
        pygame.draw.rect(flash_surf, (255, 24, 24, red_alpha), r)
    target.blit(flash_surf, (0, 0))

    inner = pygame.Rect(
        LAVA_BORDER, LAVA_BORDER, WIDTH - LAVA_BORDER * 2, HEIGHT - LAVA_BORDER * 2
    )
    border_tint = (255, 65, 65) if red_alpha > 125 else edge_col
    pygame.draw.rect(target, border_tint, inner, 3)


def dibujar_ondas(target, shockwaves):
    for sw in shockwaves:
        rad = int(sw["radius"])
        w = max(2, int(sw["width"] * (sw["alpha"] / 225.0)))
        size = rad * 2 + w * 2 + 4
        ring_surf = pygame.Surface((size, size), pygame.SRCALPHA)
        center = size // 2
        r, g, b = sw["color"]
        pygame.draw.circle(
            ring_surf, (r, g, b, int(sw["alpha"])), (center, center), rad, w
        )
        target.blit(ring_surf, (int(sw["x"]) - center, int(sw["y"]) - center))


def dibujar_cajas(target, crates):
    for c in crates:
        rect = pygame.Rect(
            int(c["x"] - c["w"] / 2), int(c["y"] - c["h"] / 2), c["w"], c["h"]
        )
        pygame.draw.rect(target, (139, 90, 43), rect)
        pygame.draw.rect(target, (210, 153, 34), rect, 2)
        pygame.draw.line(target, (210, 153, 34), rect.topleft, rect.bottomright, 2)


def dibujar_celular(target, pos, time, font_bot):
    px, py = int(pos[0]), int(pos[1])
    pulse = int(16 + math.sin(time * 0.14) * 4)
    pygame.draw.circle(target, (88, 166, 255), (px, py), pulse, 2)
    pygame.draw.rect(target, (31, 111, 235), (px - 11, py - 17, 22, 34))
    pygame.draw.rect(target, (121, 192, 255), (px - 11, py - 17, 22, 34), 2)
    tag = font_bot.render("CEL", True, (165, 214, 255))
    target.blit(tag, (px - 11, py - 31))