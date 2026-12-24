from typing import Tuple
import pygame

Color = Tuple[int, int, int]

COLOR_ROJO: Color = (218, 54, 51)
COLOR_BORDE_ROJO: Color = (140, 24, 24)
COLOR_BLANCO: Color = (245, 248, 250)
COLOR_SOMBRA_BLANCO: Color = (200, 210, 220)


def dibujar_gorro_navidad(
    target: pygame.Surface,
    cx: float,
    head_top_y: float,
    scale: float = 1.0,
) -> None:
    """Dibuja un gorro navideño fijo y estático sobre la cabeza."""
    w = 14.0 * scale
    tip_x = 18.0 * scale
    tip_y = 26.0 * scale
    rim_w = max(8, int(round(32 * scale)))
    rim_h = max(4, int(round(7 * scale)))
    pom_r = max(3, int(round(5 * scale)))
    outline = max(1, int(round(2 * scale)))

    pts = [
        (cx - w, head_top_y + 2.0 * scale),
        (cx + w, head_top_y + 2.0 * scale),
        (cx + tip_x, head_top_y - tip_y),
        (cx - 4.0 * scale, head_top_y - 12.0 * scale),
    ]
    pygame.draw.polygon(target, COLOR_ROJO, pts)
    pygame.draw.polygon(target, COLOR_BORDE_ROJO, pts, outline)

    rim_rect = pygame.Rect(
        int(round(cx - rim_w / 2.0)),
        int(round(head_top_y - rim_h * 0.45)),
        rim_w,
        rim_h,
    )
    radius = max(2, rim_h // 2)
    pygame.draw.rect(target, COLOR_BLANCO, rim_rect, border_radius=radius)
    pygame.draw.rect(target, COLOR_SOMBRA_BLANCO, rim_rect, 1, border_radius=radius)

    pom_pos = (
        int(round(cx + tip_x + 1.0 * scale)),
        int(round(head_top_y - tip_y - 1.0 * scale)),
    )
    pygame.draw.circle(target, COLOR_BLANCO, pom_pos, pom_r)
    pygame.draw.circle(target, COLOR_SOMBRA_BLANCO, pom_pos, pom_r, 1)