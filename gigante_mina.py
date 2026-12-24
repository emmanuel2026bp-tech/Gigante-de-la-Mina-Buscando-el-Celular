import math
import random
import sys
import pygame

from constantes import (
    BOSS_FIRE_ZONE_DAMAGE,
    BOSS_FIRE_ZONE_DURATION,
    BOSS_FIRE_ZONE_INTERVAL,
    CRATE_LAYOUT,
    FPS,
    HEIGHT,
    LAVA_BORDER,
    LAVA_BURN_INTERVAL,
    LAVA_DAMAGE,
    METEOR_DAMAGE,
    METEOR_IMPACT_RADIUS,
    METEOR_WARN_FRAMES,
    ROCK_COOLDOWN_FRAMES,
    WIDTH,
)
from enemigos import (
    actualizar_enemigos,
    crear_oleada,
    crear_zarek,
    dibujar_arquero_dorado,
    dibujar_guardia,
    dibujar_minero,
    dibujar_zarek,
)
from jugador import (
    crear_jugador,
    dibujar_barra_vida,
    dibujar_gigante,
    jugador_en_lava,
    mover_jugador,
)
from sonido import ProceduralAudio
from terreno import (
    crear_cajas,
    crear_pilares,
    dibujar_cajas,
    dibujar_celular,
    dibujar_destellos_polvo,
    dibujar_escombros,
    dibujar_lava_bordes,
    dibujar_ondas,
    dibujar_pilares,
    dibujar_suelo,
    draw_dashed_line,
    punto_en_obstaculos,
)
from ui import (
    draw_crosshair,
    draw_loss_overlay,
    draw_pause_menu,
    draw_start_menu,
    draw_victory_scene,
    get_menu_buttons,
    get_pause_buttons,
)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Gigante de la Mina: Buscando el Celular")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.world_surf = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.audio = ProceduralAudio()
        pygame.mouse.set_visible(True)

        self.fonts = {
            "msg": pygame.font.SysFont("segoeui", 15),
            "hud": pygame.font.SysFont("segoeui", 14, bold=True),
            "bar": pygame.font.SysFont("segoeui", 13, bold=True),
            "bot": pygame.font.SysFont("segoeui", 11),
            "btn": pygame.font.SysFont("segoeui", 22, bold=True),
            "sec": pygame.font.SysFont("segoeui", 16, bold=True),
            "body": pygame.font.SysFont("segoeui", 15),
            "title": pygame.font.SysFont("segoeui", 38, bold=True),
            "sub": pygame.font.SysFont("segoeui", 17),
            "rage": pygame.font.SysFont("segoeui", 24, bold=True),
        }

        self.reset(start_in_menu=True)

    def _active_obstacles(self):
        if self.phone_taken:
            return list(self.pillars)
        return list(self.pillars) + list(self.crates)

    def trigger_shake(self, magnitude=14.0, duration=22):
        self.shake_magnitude = max(self.shake_magnitude, magnitude)
        self.shake_timer = max(self.shake_timer, duration)

    def spawn_fire_zone(self, x, y, radius=88.0, duration=BOSS_FIRE_ZONE_DURATION):
        self.fire_zones.append(
            {
                "x": float(x),
                "y": float(y),
                "radius": float(radius),
                "life": int(duration),
                "max_life": int(duration),
                "burn_cd": 0,
            }
        )

    def spawn_meteor_warning(
        self,
        x,
        y,
        radius=METEOR_IMPACT_RADIUS,
        warn_frames=METEOR_WARN_FRAMES,
    ):
        self.meteor_warnings.append(
            {
                "x": float(x),
                "y": float(y),
                "radius": float(radius),
                "timer": int(warn_frames),
                "max_timer": int(warn_frames),
            }
        )

    def spawn_shockwave(
        self, x, y, max_radius=175, color=(255, 92, 68), width=7, speed=6.5, alpha=225
    ):
        self.shockwaves.append(
            {
                "x": float(x),
                "y": float(y),
                "radius": 18.0,
                "max_radius": float(max_radius),
                "speed": float(speed),
                "width": int(width),
                "alpha": float(alpha),
                "color": color,
            }
        )

    def spawn_pillar_wreckage(self, pl):
        self.dust_flashes.append(
            {
                "x": float(pl["x"]),
                "y": float(pl["y"]),
                "start_radius": 22.0,
                "end_radius": max(pl["w"], pl["h"]) * 1.45,
                "life": 22,
                "max_life": 22,
            }
        )
        for _ in range(5):
            angle = random.random() * math.tau
            dist = random.uniform(6.0, max(pl["w"], pl["h"]) * 0.45)
            self.debris.append(
                {
                    "x": pl["x"] + math.cos(angle) * dist,
                    "y": pl["y"] + math.sin(angle) * dist,
                    "w": random.randint(10, 18),
                    "h": random.randint(8, 15),
                }
            )

    def _spawn_heal_pickup(self, x, y, amount=20):
        self.heal_pickups.append(
            {
                "x": float(x),
                "y": float(y),
                "r": 14.0,
                "amount": int(amount),
            }
        )

    def damage_pillars_in_radius(self, cx, cy, radius, dmg=2):
        destroyed_any = False
        cracked_any = False
        for pl in self.pillars[:]:
            closest_x = max(pl["x"] - pl["w"] / 2, min(cx, pl["x"] + pl["w"] / 2))
            closest_y = max(pl["y"] - pl["h"] / 2, min(cy, pl["y"] + pl["h"] / 2))
            if math.hypot(cx - closest_x, cy - closest_y) <= radius:
                pl["hp"] -= dmg
                pl["cracked"] = True
                self.spawn_particles(pl["x"], pl["y"], (145, 156, 168), 14)
                if pl["hp"] <= 0:
                    self.spawn_pillar_wreckage(pl)
                    self._spawn_heal_pickup(pl["x"], pl["y"], amount=20)
                    self.pillars.remove(pl)
                    self.spawn_particles(pl["x"], pl["y"], (95, 106, 118), 26)
                    destroyed_any = True
                else:
                    cracked_any = True

        if destroyed_any:
            self.audio.play("crate_break")
            self.message = "¡Pilar roto! Curación (+20 HP)."
        elif cracked_any:
            self.audio.play("crate_hit")
            self.message = "¡Pilares agrietados!"

    def _boss_special_immune(self):
        return self.star_charging_timer > 0 or self.star_special_timer > 0

    def spawn_zarek(self):
        self.guards.clear()
        self.miners.clear()
        self.golden_archers.clear()
        self.enemy_projectiles.clear()
        self.fire_zones.clear()
        self.meteor_warnings.clear()
        self.lava_flash_timer = 24
        self.rage_banner_timer = 0
        self.star_special_triggered = False
        self.star_charging_timer = 0
        self.star_charging_max = FPS * 3
        self.star_special_timer = 0
        self.star_special_cd = 0
        self.star_angle = 0.0
        self.boss = crear_zarek(self.player)
        self.message = "¡Rey Zarek!"
        self.trigger_shake(magnitude=14.0, duration=18)
        self.audio.play_boss_appear(fallback="boss_jump")
        self.audio.start_boss_music(phase_two=False)

    def _emit_star_fire_streams(self, boss):
        arms = 5
        speed = 4.2
        star_spin = 0.0605
        for i in range(arms):
            ang = self.star_angle + (math.tau / arms) * i
            vx = math.cos(ang) * speed
            vy = math.sin(ang) * speed
            self.enemy_projectiles.append(
                {
                    "type": "star_beam",
                    "x": float(boss["x"] + math.cos(ang) * (boss["r"] + 10)),
                    "y": float(boss["y"] + math.sin(ang) * (boss["r"] + 10)),
                    "vx": vx,
                    "vy": vy,
                    "angle": ang,
                    "speed": speed,
                    "r": 6.5,
                    "dmg": 12,
                    "life": 195,
                    "pierce": True,
                    "breaks_pillars": False,
                }
            )
        self.star_angle = (self.star_angle + star_spin) % math.tau

    def _update_boss_special(self):
        if self.phase != "boss" or not self.boss:
            return
        b = self.boss
        max_hp = max(1, b.get("max_hp", b.get("hp", 1)))

        if not self.star_special_triggered and b["hp"] <= max_hp * 0.10:
            self.star_special_triggered = True
            self.star_charging_max = FPS * 3
            self.star_charging_timer = self.star_charging_max
            self.star_special_timer = 0
            self.star_special_cd = 0
            self.star_angle = math.atan2(
                self.player["y"] - b["y"], self.player["x"] - b["x"]
            )
            self.rage_banner_timer = 95
            self.trigger_shake(magnitude=15.0, duration=24)
            self.spawn_shockwave(
                b["x"],
                b["y"],
                max_radius=220,
                color=(255, 145, 32),
                width=7,
                speed=6.0,
            )
            try:
                self.audio.play("boss_star")
            except Exception:
                self.audio.play("boss_slam")
            self.message = "Rey Zarek cargando Estrella de Fuego (3s)... ¡Inmune!"

        if self.star_charging_timer > 0:
            self.star_charging_timer -= 1
            b["invuln"] = max(b.get("invuln", 0), 2)
            self.star_angle = (self.star_angle + 0.055) % math.tau
            self.trigger_shake(magnitude=10.5, duration=4)
            if self.time % 4 == 0:
                ang = random.random() * math.tau
                dist = random.uniform(35.0, 125.0)
                self.spawn_particles(
                    b["x"] + math.cos(ang) * dist,
                    b["y"] + math.sin(ang) * dist,
                    (255, 150, 40),
                    3,
                )
            if self.star_charging_timer == 0:
                self.star_special_timer = 270
                self.star_special_cd = 0
                self.trigger_shake(magnitude=17.0, duration=28)
                self.spawn_shockwave(
                    b["x"],
                    b["y"],
                    max_radius=280,
                    color=(255, 80, 20),
                    width=9,
                    speed=8.5,
                )
                self.message = "¡ESTRELLA DE FUEGO! Rodéalo por los bordes."

        elif self.star_special_timer > 0:
            self.star_special_timer -= 1
            b["invuln"] = max(b.get("invuln", 0), 2)
            self.trigger_shake(magnitude=8.5, duration=4)
            if self.star_special_cd <= 0:
                self._emit_star_fire_streams(b)
                self.star_special_cd = 5
            else:
                self.star_special_cd -= 1

    def reset(self, start_in_menu=False):
        self.audio.stop_music()
        phone_crate_index = random.randrange(len(CRATE_LAYOUT))
        self.phase = "menu" if start_in_menu else "playing"
        self.phase_before_pause = "playing"
        self.chained = True
        self.phone_found = False
        self.phone_taken = False
        self.phone_dropped = False
        self.phone_pos = None
        self.wave = 1
        self.time = 0
        self.win_time = 0
        self.lava_burn_cd = 0
        self.lava_flash_timer = 0
        self.rage_banner_timer = 0
        self.star_special_triggered = False
        self.star_charging_timer = 0
        self.star_charging_max = FPS * 3
        self.star_special_timer = 0
        self.star_special_cd = 0
        self.star_angle = 0.0
        self.shake_timer = 0
        self.shake_magnitude = 0.0

        self.player = crear_jugador()
        self.rocks = []
        self.enemy_projectiles = []
        self.fire_zones = []
        self.meteor_warnings = []
        self.heal_pickups = []
        self.particles = []
        self.shockwaves = []
        self.debris = []
        self.dust_flashes = []
        self.pillars = crear_pilares()
        self.crates = crear_cajas(phone_crate_index)
        self.guards, self.miners = crear_oleada(1)
        self.golden_archers = []
        self.boss = None
        self.message = "Rompe cajas y busca el celular."
        if not start_in_menu:
            self.audio.start_search_music()

    def toggle_pause(self):
        if self.phase == "paused":
            self.phase = self.phase_before_pause
            self.audio.set_music_paused(False)
            self.audio.play("pause_toggle")
        elif self.phase in ("playing", "boss", "pickup"):
            self.phase_before_pause = self.phase
            self.phase = "paused"
            self.audio.set_music_paused(True)
            self.audio.play("pause_toggle")

    def handle_button_click(self, mouse_pos):
        if self.phase == "menu":
            for action, _, rect, _ in get_menu_buttons():
                if rect.collidepoint(mouse_pos) and action == "play":
                    self.audio.play("ui_click")
                    self.phase = "playing"
                    self.audio.start_search_music()
        elif self.phase == "paused":
            for action, _, rect, _ in get_pause_buttons():
                if rect.collidepoint(mouse_pos):
                    self.audio.play("ui_click")
                    if action == "continue":
                        self.toggle_pause()
                    elif action == "restart":
                        self.reset(start_in_menu=False)
                    elif action == "exit":
                        pygame.quit()
                        sys.exit()

    def spawn_particles(self, x, y, color, count=10):
        for _ in range(count):
            ang = random.random() * math.tau
            spd = 1.0 + random.random() * 3.4
            self.particles.append(
                {
                    "x": x,
                    "y": y,
                    "vx": math.cos(ang) * spd,
                    "vy": math.sin(ang) * spd,
                    "life": 24 + random.random() * 14,
                    "color": color,
                }
            )

    def throw_rock(self, mouse_pos):
        p = self.player
        if p["cooldown"] > 0 or self.phase not in ("playing", "boss"):
            return
        angle = math.atan2(mouse_pos[1] - p["y"], mouse_pos[0] - p["x"])
        p["aim_angle"] = angle
        p["throw_anim"] = 12
        p["bag_shake"] = 10
        spawn_x = p["x"] + math.cos(angle) * 34
        spawn_y = p["y"] + math.sin(angle) * 34
        if punto_en_obstaculos(spawn_x, spawn_y, 7.5, self.pillars):
            spawn_x, spawn_y = p["x"], p["y"]
        self.rocks.append(
            {
                "x": spawn_x,
                "y": spawn_y,
                "vx": math.cos(angle) * 9.2,
                "vy": math.sin(angle) * 9.2,
                "r": 7.5,
                "dmg": 1,
                "life": 74,
            }
        )
        p["cooldown"] = ROCK_COOLDOWN_FRAMES
        self.audio.play("throw")

    def damage_player(self, dmg, msg=None, ignore_invuln=False, play_hurt_sound=True):
        p = self.player
        if (not ignore_invuln and p["invuln"] > 0) or self.phase in (
            "won",
            "lost",
            "menu",
            "paused",
        ):
            return
        p["hp"] -= dmg
        if not ignore_invuln:
            p["invuln"] = 34
        self.spawn_particles(p["x"], p["y"], (255, 123, 114), 12)
        if p["hp"] <= 0:
            p["hp"] = 0
            self.phase = "lost"
            self.audio.stop_music()
            self.audio.play("defeat")
            self.message = msg or "¡Derrota! Pulsa R."
        elif play_hurt_sound:
            self.audio.play("player_hurt")

    def _update_fire_zones(self, player):
        for fz in self.fire_zones[:]:
            fz["life"] -= 1
            if fz["burn_cd"] > 0:
                fz["burn_cd"] -= 1
            if self.time % 6 == 0:
                ang = random.random() * math.tau
                dist = random.uniform(0.0, fz["radius"] * 0.85)
                self.spawn_particles(
                    fz["x"] + math.cos(ang) * dist,
                    fz["y"] + math.sin(ang) * dist,
                    (255, 115, 28) if random.random() < 0.7 else (255, 215, 70),
                    2,
                )
            if (
                fz["burn_cd"] <= 0
                and math.hypot(player["x"] - fz["x"], player["y"] - fz["y"])
                <= fz["radius"] + player["r"] * 0.45
            ):
                fz["burn_cd"] = BOSS_FIRE_ZONE_INTERVAL
                self.lava_flash_timer = max(self.lava_flash_timer, 10)
                self.audio.play("lava")
                self.damage_player(
                    BOSS_FIRE_ZONE_DAMAGE,
                    "¡Quemado por el fuego del Rey!",
                    ignore_invuln=True,
                    play_hurt_sound=False,
                )
            if fz["life"] <= 0:
                self.fire_zones.remove(fz)

    def _spawn_meteor_burst(self, x, y):
        return

    def _update_meteor_warnings(self, player):
        for mw in self.meteor_warnings[:]:
            mw["timer"] -= 1
            if mw["timer"] <= 0:
                self.meteor_warnings.remove(mw)
                self._spawn_meteor_burst(mw["x"], mw["y"])
                self.spawn_shockwave(
                    mw["x"],
                    mw["y"],
                    max_radius=mw["radius"] * 1.45,
                    color=(255, 95, 35),
                    width=7,
                    speed=7.5,
                )
                self.spawn_particles(mw["x"], mw["y"], (255, 130, 40), 28)
                self.trigger_shake(magnitude=15.0, duration=18)
                self.audio.play("boss_slam")
                self.damage_pillars_in_radius(
                    mw["x"], mw["y"], mw["radius"] * 0.85, dmg=2
                )
                if (
                    math.hypot(player["x"] - mw["x"], player["y"] - mw["y"])
                    <= mw["radius"] + player["r"] * 0.4
                ):
                    self.damage_player(
                        METEOR_DAMAGE,
                        "¡Un meteoro de la Lluvia de Fuego te aplastó!",
                        ignore_invuln=True,
                        play_hurt_sound=False,
                    )

    def update(self, keys, mouse_pos, mouse_down):
        if self.phase in ("menu", "paused", "lost"):
            return
        self.time += 1

        if self.rage_banner_timer > 0:
            self.rage_banner_timer -= 1
        if self.shake_timer > 0:
            self.shake_timer -= 1
            if self.shake_timer == 0:
                self.shake_magnitude = 0.0
        if self.lava_flash_timer > 0:
            self.lava_flash_timer -= 1

        for sw in self.shockwaves[:]:
            sw["radius"] += sw["speed"]
            progress = (sw["radius"] - 18.0) / max(1.0, sw["max_radius"] - 18.0)
            sw["alpha"] = max(0.0, 225.0 * (1.0 - progress))
            if sw["radius"] >= sw["max_radius"] or sw["alpha"] <= 2.0:
                self.shockwaves.remove(sw)

        for df in self.dust_flashes[:]:
            df["life"] -= 1
            if df["life"] <= 0:
                self.dust_flashes.remove(df)

        if self.phase == "won":
            if self.time % 14 == 0:
                self.spawn_particles(
                    180 + random.random() * (WIDTH - 360),
                    110 + random.random() * 140,
                    (63, 185, 80) if random.random() < 0.5 else (255, 215, 0),
                    6,
                )
            for pt in self.particles[:]:
                pt["x"] += pt["vx"]
                pt["y"] += pt["vy"]
                pt["life"] -= 1
                if pt["life"] <= 0:
                    self.particles.remove(pt)
            return

        obstacles = self._active_obstacles()
        p = self.player
        mover_jugador(p, keys, mouse_pos, obstacles)
        self._update_fire_zones(p)
        self._update_meteor_warnings(p)

        if self.lava_burn_cd > 0:
            self.lava_burn_cd -= 1
        if mouse_down:
            self.throw_rock(mouse_pos)

        for hp_orb in self.heal_pickups[:]:
            if (
                math.hypot(p["x"] - hp_orb["x"], p["y"] - hp_orb["y"])
                < p["r"] + hp_orb["r"]
            ):
                max_hp = p.get("max_hp", 100)
                before = p["hp"]
                p["hp"] = min(max_hp, p["hp"] + hp_orb["amount"])
                curado = p["hp"] - before
                self.heal_pickups.remove(hp_orb)
                self.spawn_particles(p["x"], p["y"], (63, 225, 118), 22)
                try:
                    self.audio.play("phone_pickup")
                except Exception:
                    self.audio.play("ui_click")
                self.message = f"¡Curación +{curado} HP!"

        if self.phase == "boss" and self.boss:
            if self.time % 8 == 0:
                edge = random.choice(["top", "bottom", "left", "right"])
                if edge == "top":
                    self.spawn_particles(
                        random.uniform(0, WIDTH),
                        random.uniform(0, LAVA_BORDER),
                        (255, 140, 26),
                        3,
                    )
                elif edge == "bottom":
                    self.spawn_particles(
                        random.uniform(0, WIDTH),
                        random.uniform(HEIGHT - LAVA_BORDER, HEIGHT),
                        (255, 140, 26),
                        3,
                    )
                elif edge == "left":
                    self.spawn_particles(
                        random.uniform(0, LAVA_BORDER),
                        random.uniform(0, HEIGHT),
                        (255, 140, 26),
                        3,
                    )
                else:
                    self.spawn_particles(
                        random.uniform(WIDTH - LAVA_BORDER, WIDTH),
                        random.uniform(0, HEIGHT),
                        (255, 140, 26),
                        3,
                    )

            if jugador_en_lava(p) and self.lava_burn_cd <= 0:
                self.lava_flash_timer = 14
                self.trigger_shake(magnitude=7.5, duration=10)
                self.audio.play("lava")
                self.damage_player(
                    LAVA_DAMAGE,
                    "¡Lava!",
                    ignore_invuln=True,
                    play_hurt_sound=False,
                )
                self.lava_burn_cd = LAVA_BURN_INTERVAL

        for r in self.rocks[:]:
            r["x"] += r["vx"]
            r["y"] += r["vy"]
            r["life"] -= 1
            hit = False

            if punto_en_obstaculos(r["x"], r["y"], r["r"], self.pillars):
                hit = True
                self.audio.play("crate_hit")
                self.spawn_particles(r["x"], r["y"], (145, 156, 168), 8)

            if not hit and not self.phone_taken:
                for c in self.crates[:]:
                    if (
                        c["x"] - c["w"] / 2 - r["r"]
                        < r["x"]
                        < c["x"] + c["w"] / 2 + r["r"]
                        and c["y"] - c["h"] / 2 - r["r"]
                        < r["y"]
                        < c["y"] + c["h"] / 2 + r["r"]
                    ):
                        c["hp"] -= 1
                        hit = True
                        self.spawn_particles(r["x"], r["y"], (201, 154, 91), 8)
                        if c["hp"] <= 0:
                            self.audio.play("crate_break")
                            self.spawn_particles(c["x"], c["y"], (185, 130, 68), 18)
                            if c["has_phone"]:
                                self.phone_found = True
                                self.phone_pos = (c["x"], c["y"])
                                self.message = "¡Celular hallado!"
                                self.spawn_particles(
                                    c["x"], c["y"], (88, 166, 255), 24
                                )
                            self.crates.remove(c)
                        else:
                            self.audio.play("crate_hit")
                        break

            if not hit:
                for gd in self.guards[:]:
                    if math.hypot(r["x"] - gd["x"], r["y"] - gd["y"]) < r["r"] + gd["r"]:
                        gd["hp"] -= r["dmg"]
                        hit = True
                        self.spawn_particles(r["x"], r["y"], (248, 81, 73), 10)
                        if gd["hp"] <= 0:
                            self.audio.play("guard_defeat")
                            self.spawn_particles(gd["x"], gd["y"], (201, 209, 217), 18)
                            self.guards.remove(gd)
                        else:
                            self.audio.play("enemy_hit")
                        break

            if not hit:
                for mn in self.miners[:]:
                    if math.hypot(r["x"] - mn["x"], r["y"] - mn["y"]) < r["r"] + mn["r"]:
                        mn["hp"] -= r["dmg"]
                        hit = True
                        self.spawn_particles(r["x"], r["y"], (210, 153, 34), 10)
                        if mn["hp"] <= 0:
                            self.audio.play("miner_defeat")
                            self.spawn_particles(mn["x"], mn["y"], (184, 115, 51), 18)
                            self.miners.remove(mn)
                        else:
                            self.audio.play("enemy_hit")
                        break

            if not hit:
                for ar in self.golden_archers[:]:
                    if math.hypot(r["x"] - ar["x"], r["y"] - ar["y"]) < r["r"] + ar["r"]:
                        ar["hp"] -= r["dmg"]
                        hit = True
                        self.spawn_particles(r["x"], r["y"], (255, 215, 0), 10)
                        if ar["hp"] <= 0:
                            self.audio.play("guard_defeat")
                            self.spawn_particles(ar["x"], ar["y"], (255, 224, 102), 18)
                            self.golden_archers.remove(ar)
                        else:
                            self.audio.play("enemy_hit")
                        break

            if (
                not hit
                and self.boss
                and self.boss["jump_phase"] != "air"
                and not self.boss.get("retreat_active")
            ):
                b = self.boss
                if math.hypot(r["x"] - b["x"], r["y"] - b["y"]) < r["r"] + b["r"]:
                    hit = True
                    in_meteor = b.get("meteor_phase") in ("ascend", "raining", "descend")
                    if self._boss_special_immune() or in_meteor:
                        self.spawn_particles(r["x"], r["y"], (255, 224, 102), 8)
                        self.audio.play("crate_hit")
                    else:
                        b["hp"] -= r["dmg"]
                        b["invuln"] = 6
                        self.spawn_particles(r["x"], r["y"], (255, 215, 0), 12)
                        if b["hp"] <= 0:
                            self.spawn_particles(b["x"], b["y"], (88, 166, 255), 48)
                            self.spawn_shockwave(
                                b["x"],
                                b["y"],
                                max_radius=230,
                                color=(255, 215, 0),
                                width=8,
                                speed=7.5,
                            )
                            self.trigger_shake(magnitude=16.0, duration=26)
                            self.audio.stop_music()
                            self.audio.play("boss_defeat")
                            self.phone_dropped = True
                            self.phone_pos = (b["x"], b["y"])
                            self.enemy_projectiles.clear()
                            self.fire_zones.clear()
                            self.meteor_warnings.clear()
                            self.golden_archers.clear()
                            self.boss = None
                            self.star_charging_timer = 0
                            self.star_special_timer = 0
                            self.phase = "pickup"
                            self.message = "¡Rey derrotado! Recoge el celular."
                        else:
                            self.audio.play("enemy_hit")

            if (
                hit
                or r["life"] <= 0
                or not (0 <= r["x"] <= WIDTH and 0 <= r["y"] <= HEIGHT)
            ):
                self.rocks.remove(r)

        if not self._boss_special_immune():
            actualizar_enemigos(self, p, obstacles)
        self._update_boss_special()

        if self.phase == "playing":
            self.audio.start_search_music()
        elif self.phase == "boss" and self.boss:
            self.audio.start_boss_music(phase_two=bool(self.boss.get("phase_two")))
        elif self.phase in ("pickup", "won", "lost"):
            self.audio.stop_music()

        for ep in self.enemy_projectiles[:]:
            homing_rate = ep.get("homing_rate", 0.0)
            if homing_rate > 0.0 and ep["life"] > 50:
                desired = math.atan2(p["y"] - ep["y"], p["x"] - ep["x"])
                diff = (desired - ep["angle"] + math.pi) % math.tau - math.pi
                ep["angle"] += max(-homing_rate, min(homing_rate, diff))
                spd = ep.get("speed", math.hypot(ep["vx"], ep["vy"]))
                ep["vx"] = math.cos(ep["angle"]) * spd
                ep["vy"] = math.sin(ep["angle"]) * spd

            ep["x"] += ep["vx"]
            ep["y"] += ep["vy"]
            ep["life"] -= 1

            if ep.get("breaks_pillars", False):
                hit_pillar = punto_en_obstaculos(ep["x"], ep["y"], ep["r"], self.pillars)
                if hit_pillar and ep.get("pillar_cd", 0) <= 0:
                    self.damage_pillars_in_radius(ep["x"], ep["y"], ep["r"] + 16, dmg=2)
                    ep["pillar_cd"] = 14
            if ep.get("pillar_cd", 0) > 0:
                ep["pillar_cd"] -= 1

            if not ep.get("pierce", False) and punto_en_obstaculos(
                ep["x"], ep["y"], ep["r"], obstacles
            ):
                self.spawn_particles(ep["x"], ep["y"], (160, 170, 182), 6)
                self.enemy_projectiles.remove(ep)
                continue
            if math.hypot(ep["x"] - p["x"], ep["y"] - p["y"]) < ep["r"] + p["r"]:
                self.damage_player(ep["dmg"], "¡Derrota! Pulsa R.")
                if ep.get("type") != "star_beam":
                    self.enemy_projectiles.remove(ep)
                continue
            if ep["life"] <= 0 or not (0 <= ep["x"] <= WIDTH and 0 <= ep["y"] <= HEIGHT):
                self.enemy_projectiles.remove(ep)

        if (
            self.phase == "playing"
            and self.phone_found
            and not self.phone_taken
            and self.phone_pos
        ):
            if (
                math.hypot(p["x"] - self.phone_pos[0], p["y"] - self.phone_pos[1])
                < p["r"] + 24
            ):
                self.phone_taken = True
                self.phase = "boss"
                self.crates.clear()
                self.audio.play("phone_pickup")
                self.spawn_particles(p["x"], p["y"], (255, 215, 0), 34)
                self.spawn_zarek()

        if self.phase == "pickup" and self.phone_dropped and self.phone_pos:
            if (
                math.hypot(p["x"] - self.phone_pos[0], p["y"] - self.phone_pos[1])
                < p["r"] + 26
            ):
                self.phone_dropped = False
                self.chained = False
                self.phase = "won"
                self.win_time = self.time
                self.audio.stop_music()
                self.audio.play("phone_pickup")
                self.audio.play("victory")
                self.spawn_particles(p["x"], p["y"], (63, 185, 80), 50)
                self.message = "¡Celular recuperado!"

        for pt in self.particles[:]:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["life"] -= 1
            if pt["life"] <= 0:
                self.particles.remove(pt)

    def _draw_fire_zones(self, target):
        for fz in self.fire_zones:
            rad = int(fz["radius"])
            ratio = max(0.0, fz["life"] / max(1, fz["max_life"]))
            pulse = 0.78 + 0.22 * math.sin(self.time * 0.28 + fz["x"] * 0.02)
            alpha = int(min(185, 135 * ratio * pulse))
            surf = pygame.Surface((rad * 2 + 12, rad * 2 + 12), pygame.SRCALPHA)
            cx = cy = rad + 6
            pygame.draw.circle(surf, (235, 62, 18, alpha), (cx, cy), rad)
            pygame.draw.circle(
                surf,
                (255, 175, 45, int(alpha * 0.85)),
                (cx, cy),
                max(6, int(rad * 0.62)),
            )
            pygame.draw.circle(surf, (255, 95, 30, 225), (cx, cy), rad, 3)
            target.blit(surf, (int(fz["x"]) - cx, int(fz["y"]) - cy))

    def _draw_meteor_warnings(self, target):
        for mw in self.meteor_warnings:
            rad = int(mw["radius"])
            progress = 1.0 - (mw["timer"] / max(1, mw["max_timer"]))
            surf = pygame.Surface((rad * 2 + 10, rad * 2 + 10), pygame.SRCALPHA)
            cx = cy = rad + 5
            pygame.draw.circle(surf, (255, 90, 30, 42), (cx, cy), rad)
            pygame.draw.circle(surf, (255, 140, 50, 145), (cx, cy), rad, 2)
            inner_r = max(4, int(rad * progress))
            pygame.draw.circle(surf, (255, 210, 90, 165), (cx, cy), inner_r, 2)
            target.blit(surf, (int(mw["x"]) - cx, int(mw["y"]) - cy))

    def _draw_boss_special_charge(self, target):
        if self.phase != "boss" or not self.boss:
            return
        b = self.boss
        if b.get("meteor_phase") == "raining" or b.get("retreat_active"):
            return
        cx, cy = int(b["x"]), int(b["y"])
        if self.star_charging_timer > 0:
            ratio = 1.0 - (self.star_charging_timer / max(1, self.star_charging_max))
            radius = int(38 + ratio * 115)
            pygame.draw.circle(target, (255, 130, 30), (cx, cy), radius, 3)
            for i in range(5):
                ang = self.star_angle + (math.tau / 5) * i
                gx = int(cx + math.cos(ang) * (radius + 24))
                gy = int(cy + math.sin(ang) * (radius + 24))
                pygame.draw.line(target, (255, 224, 102), (cx, cy), (gx, gy), 2)
            secs = max(0.1, self.star_charging_timer / FPS)
            tag = self.fonts["hud"].render(
                f"CARGANDO {secs:.1f}s (INMUNE)", True, (255, 224, 102)
            )
            target.blit(tag, (cx - tag.get_width() // 2, cy - b["r"] - 36))
        elif self.star_special_timer > 0:
            pygame.draw.circle(target, (255, 224, 102), (cx, cy), int(b["r"]) + 10, 3)
            tag = self.fonts["hud"].render("INMUNE", True, (255, 224, 102))
            target.blit(tag, (cx - tag.get_width() // 2, cy - b["r"] - 36))

    def _draw_phase_two_tint(self, target):
        pulse = 0.5 + 0.5 * math.sin(self.time * 0.14)
        charging_boost = 28 if (self.boss and self.boss.get("stream_charging")) else 0
        base_alpha = int(min(115, 38 + pulse * 24 + charging_boost))
        tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        tint.fill((175, 18, 18, base_alpha))

        border_alpha = int(min(200, 75 + pulse * 55 + charging_boost * 1.5))
        border_thick = 42
        pygame.draw.rect(tint, (255, 34, 28, border_alpha), (0, 0, WIDTH, border_thick))
        pygame.draw.rect(
            tint,
            (255, 34, 28, border_alpha),
            (0, HEIGHT - border_thick, WIDTH, border_thick),
        )
        pygame.draw.rect(tint, (255, 34, 28, border_alpha), (0, 0, border_thick, HEIGHT))
        pygame.draw.rect(
            tint,
            (255, 34, 28, border_alpha),
            (WIDTH - border_thick, 0, border_thick, HEIGHT),
        )
        target.blit(tint, (0, 0))

    def _draw_heal_pickups(self, target):
        for hp_orb in self.heal_pickups:
            bob = math.sin(self.time * 0.12 + hp_orb["x"] * 0.03) * 3.0
            cx, cy = int(hp_orb["x"]), int(hp_orb["y"] + bob)
            r = int(hp_orb["r"])
            pygame.draw.circle(target, (22, 101, 52), (cx, cy), r + 3)
            pygame.draw.circle(target, (63, 225, 118), (cx, cy), r)
            pygame.draw.circle(target, (220, 255, 232), (cx, cy), r, 2)
            pygame.draw.rect(target, (255, 255, 255), (cx - 6, cy - 2, 12, 4))
            pygame.draw.rect(target, (255, 255, 255), (cx - 2, cy - 6, 4, 12))
            tag = self.fonts["bot"].render("+20", True, (220, 255, 232))
            target.blit(tag, (cx - tag.get_width() // 2, cy - r - 14))

    def draw(self, mouse_pos):
        target = self.world_surf
        dibujar_suelo(target)

        if self.phase == "boss":
            dibujar_lava_bordes(target, self.time, self.lava_flash_timer)
        self._draw_fire_zones(target)
        self._draw_meteor_warnings(target)
        dibujar_ondas(target, self.shockwaves)
        dibujar_pilares(target, self.pillars)
        dibujar_escombros(target, self.debris)
        dibujar_destellos_polvo(target, self.dust_flashes)
        dibujar_cajas(target, self.crates)
        self._draw_heal_pickups(target)

        if (self.phone_found and not self.phone_taken and self.phone_pos) or (
            self.phone_dropped and self.phone_pos
        ):
            dibujar_celular(target, self.phone_pos, self.time, self.fonts["bot"])

        for gd in self.guards:
            dibujar_guardia(target, gd)
        for mn in self.miners:
            dibujar_minero(target, mn)
        for ar in self.golden_archers:
            dibujar_arquero_dorado(target, ar)
        dibujar_zarek(target, self.boss, self.fonts["bar"])
        self._draw_boss_special_charge(target)

        if self.phase != "won":
            draw_dashed_line(
                target,
                (80, 95, 92),
                (self.player["x"], self.player["y"]),
                mouse_pos,
                5,
                5,
                2,
            )
            dibujar_gigante(
                target, self.player, self.chained, self.phase, self.time
            )

        for r in self.rocks:
            pygame.draw.circle(
                target, (177, 186, 196), (int(r["x"]), int(r["y"])), int(r["r"])
            )

        for ep in self.enemy_projectiles:
            ex, ey, er = int(ep["x"]), int(ep["y"]), int(ep["r"])
            if ep["type"] == "golden_arrow":
                pygame.draw.circle(target, (255, 215, 0), (ex, ey), er + 2)
                pygame.draw.circle(
                    target, (255, 250, 210), (ex, ey), max(2, er // 2)
                )
                continue
            if ep["type"] == "star_beam":
                pygame.draw.circle(target, (255, 92, 26), (ex, ey), er + 3)
                pygame.draw.circle(
                    target, (255, 224, 102), (ex, ey), max(3, int(ep["r"] * 0.55))
                )
                continue
            if ep["type"] == "seismic":
                pygame.draw.circle(target, (255, 140, 26), (ex, ey), er + 4, 3)
                pygame.draw.circle(target, (255, 225, 90), (ex, ey), er)
                continue
            if ep["type"] == "fire_stream":
                pygame.draw.circle(target, (255, 92, 26), (ex, ey), er + 3)
                pygame.draw.circle(
                    target, (255, 224, 102), (ex, ey), max(3, int(ep["r"] * 0.55))
                )
                continue
            col = (
                (255, 215, 0)
                if ep["type"] == "royal"
                else (255, 77, 77)
                if ep["type"] == "ring"
                else (255, 123, 114)
                if ep["type"] == "baton"
                else (227, 179, 65)
            )
            pygame.draw.circle(target, col, (ex, ey), er)

        for pt in self.particles:
            pygame.draw.rect(
                target, pt["color"], (int(pt["x"]), int(pt["y"]), 4, 4)
            )

        if self.phase == "boss" and self.boss and self.boss.get("phase_two"):
            self._draw_phase_two_tint(target)

        pygame.draw.rect(target, (13, 17, 23), (14, 14, WIDTH - 28, 32))
        msg_col = (
            (255, 123, 114)
            if (self.boss and self.boss.get("phase_two"))
            else (230, 237, 243)
        )
        msg = self.fonts["msg"].render(self.message, True, msg_col)
        target.blit(msg, (26, 21))

        if self.phase not in ("menu", "won"):
            dibujar_barra_vida(target, self.player, self.fonts["bar"])

        alive = (
            len(self.guards)
            + len(self.miners)
            + len(self.golden_archers)
            + (1 if self.boss else 0)
        )
        cd_txt = (
            f"{self.player['cooldown'] / 60:.1f}s"
            if self.player["cooldown"] > 0
            else "Listo"
        )
        audio_txt = "OFF" if self.audio.muted else "ON"
        hud = self.fonts["hud"].render(
            f"Fase: {self.phase.upper()}  |  Roca CD: {cd_txt}  |  Enemigos: {alive}  |  Audio: {audio_txt} [M]  |  [P/ESC] Pausa",
            True,
            (201, 209, 217),
        )
        target.blit(hud, (WIDTH - hud.get_width() - 20, 58))

        if self.rage_banner_timer > 0 and self.phase == "boss":
            alpha = min(255, int((self.rage_banner_timer / 40.0) * 255))
            banner = pygame.Surface((WIDTH - 340, 58), pygame.SRCALPHA)
            pygame.draw.rect(
                banner, (64, 8, 12, int(alpha * 0.88)), banner.get_rect(), border_radius=8
            )
            pygame.draw.rect(
                banner, (255, 77, 77, alpha), banner.get_rect(), 3, border_radius=8
            )
            txt = self.fonts["rage"].render(
                "¡ESTRELLA DE FUEGO! RODÉALO", True, (255, 224, 102)
            )
            txt.set_alpha(alpha)
            banner.blit(txt, (banner.get_width() // 2 - txt.get_width() // 2, 14))
            target.blit(banner, (170, 106))

        ox = oy = 0
        if self.shake_timer > 0 and self.phase not in ("menu", "paused"):
            amp = self.shake_magnitude * (self.shake_timer / 28.0)
            ox = int(random.uniform(-amp, amp))
            oy = int(random.uniform(-amp, amp))
        self.screen.fill((10, 12, 14))
        self.screen.blit(target, (ox, oy))

        if self.phase == "menu":
            pygame.mouse.set_visible(True)
            draw_start_menu(self.screen, self.fonts, mouse_pos)
        elif self.phase == "paused":
            pygame.mouse.set_visible(True)
            draw_pause_menu(self.screen, self.fonts, mouse_pos)
        elif self.phase == "won":
            pygame.mouse.set_visible(True)
            draw_victory_scene(self.screen, self.fonts, self.time, self.win_time)
        elif self.phase == "lost":
            pygame.mouse.set_visible(True)
            draw_loss_overlay(self.screen, self.fonts)
        else:
            pygame.mouse.set_visible(False)
            draw_crosshair(self.screen, self.phase, self.player["cooldown"], mouse_pos)

        pygame.display.flip()

    def run(self):
        mouse_down = False
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_p, pygame.K_ESCAPE):
                        self.toggle_pause()
                        mouse_down = False
                    elif event.key == pygame.K_m:
                        muted = self.audio.toggle_mute()
                        self.message = (
                            "Audio silenciado (M)." if muted else "Audio activado (M)."
                        )
                    elif event.key == pygame.K_r and self.phase != "menu":
                        self.reset(start_in_menu=False)
                        mouse_down = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.phase in ("menu", "paused"):
                        self.handle_button_click(event.pos)
                    else:
                        mouse_down = True
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    mouse_down = False

            keys = pygame.key.get_pressed()
            mouse_pos = pygame.mouse.get_pos()
            self.update(keys, mouse_pos, mouse_down)
            self.draw(mouse_pos)
            self.clock.tick(FPS)


if __name__ == "__main__":
    Game().run()