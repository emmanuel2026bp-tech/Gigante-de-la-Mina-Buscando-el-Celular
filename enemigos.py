import math
import random
import pygame
from constantes import (
    BOSS_SLAM_DAMAGE,
    BOSS_SLAM_DAMAGE_P2,
    FPS,
    HEIGHT,
    LAVA_BORDER,
    METEOR_RAIN_DURATION,
    METEOR_SPAWN_INTERVAL,
    WIDTH,
)
from terreno import draw_rotated_rect, resolver_colision_circulo_rects


def crear_oleada(wave_num=1):
    guard_count = min(4, 2 + (wave_num - 1) // 2)
    miner_count = min(4, 3 + (wave_num % 2))
    guards = []
    miners = []

    for i in range(guard_count):
        y = 155 + ((i * 195) % 415)
        direction = 1 if i % 2 == 0 else -1
        guards.append(
            {
                "x": 540.0 if i % 2 == 0 else 890.0,
                "y": float(y),
                "r": 16,
                "hp": 7 + int(wave_num * 0.8),
                "vx": direction * (1.25 + min(0.8, wave_num * 0.1)),
                "min_x": 420,
                "max_x": 1110,
                "cd": 65 + i * 20,
                "angle": math.pi,
            }
        )

    for i in range(miner_count):
        miners.append(
            {
                "x": float(510 + i * 170),
                "y": 245.0 if i % 2 == 0 else 445.0,
                "r": 14,
                "hp": 4 + int(wave_num * 0.6),
                "speed": 1.3 + min(0.7, wave_num * 0.08),
                "cd": 55 + i * 15,
                "angle": 0.0,
            }
        )

    return guards, miners


def crear_zarek(player):
    cx, cy = WIDTH / 2, HEIGHT / 2
    return {
        "name": "Rey Zarek",
        "x": min(WIDTH - LAVA_BORDER - 90, player["x"] + 200),
        "y": player["y"],
        "target_x": cx,
        "target_y": cy,
        "entering": True,
        "entry_timer": 45,
        "r": 30,
        "hp": 100,
        "max_hp": 100,
        "phase_two": False,
        "phase_two_triggered": False,
        "retreat_active": False,
        "retreat_timer": 0,
        "retreat_duration": FPS * 5,
        "stream_charging": False,
        "stream_charge_timer": 0,
        "stream_charge_total": FPS * 2,
        "stream_pending_shots": 54,
        "stream_pending_turn_dir": 1,
        "stream_active": False,
        "stream_shots_left": 0,
        "stream_timer": 0,
        "stream_angle": math.pi,
        "stream_turn_dir": 1,
        "tremor_x": 0.0,
        "tremor_y": 0.0,
        "angle": math.pi,
        "cd": 50,
        "attack_index": 0,
        "jump_phase": "none",
        "jump_timer": 0,
        "jump_total_timer": 52,
        "jump_start_x": cx,
        "jump_start_y": cy,
        "jump_x": cx,
        "jump_y": cy,
        "jump_radius": 96,
        "jump_height": 0.0,
        "meteor_phase": "none",
        "meteor_timer": 0,
        "meteor_spawn_cd": 0,
        "meteor_cooldown": FPS * 8,
        "burst_queue": 0,
        "burst_timer": 0,
        "invuln": 0,
        "has_phone": True,
    }


def _crear_arqueros_dorados(boss):
    cx, cy = WIDTH / 2.0, HEIGHT / 2.0
    offset_x = 42.0
    spawn_coords = [
        (cx - offset_x, cy),
        (cx + offset_x, cy),
    ]
    archers = []
    for idx, (ax, ay) in enumerate(spawn_coords):
        archers.append(
            {
                "x": float(ax),
                "y": float(ay),
                "r": 15,
                "hp": 5,
                "max_hp": 5,
                "speed": 1.15,
                "cd": 55 + idx * 25,
                "angle": math.pi if idx == 0 else 0.0,
            }
        )
    return archers


def calcular_intercepcion(ox, oy, speed, player, lead_blend=0.65, max_lead_time=42.0):
    vx, vy = player.get("vx", 0.0), player.get("vy", 0.0)
    direct_angle = math.atan2(player["y"] - oy, player["x"] - ox)
    dist = math.hypot(player["x"] - ox, player["y"] - oy)
    if speed <= 0.01:
        return direct_angle

    t = min(max_lead_time, dist / speed)
    for _ in range(3):
        px = player["x"] + vx * t
        py = player["y"] + vy * t
        t = min(max_lead_time, math.hypot(px - ox, py - oy) / speed)

    lead_angle = math.atan2(player["y"] + vy * t - oy, player["x"] + vx * t - ox)
    delta = (lead_angle - direct_angle + math.pi) % math.tau - math.pi
    return direct_angle + delta * lead_blend


def _girar_angulo(actual, objetivo, paso):
    diff = (objetivo - actual + math.pi) % math.tau - math.pi
    if abs(diff) <= paso:
        return objetivo
    return actual + paso * (1.0 if diff > 0 else -1.0)


def _crear_proyectil(
    ptype,
    x,
    y,
    angle,
    speed,
    r,
    life,
    dmg,
    pierce=False,
    breaks_pillars=False,
    homing_rate=0.0,
):
    return {
        "type": ptype,
        "x": x,
        "y": y,
        "vx": math.cos(angle) * speed,
        "vy": math.sin(angle) * speed,
        "speed": speed,
        "angle": angle,
        "r": r,
        "life": life,
        "dmg": dmg,
        "pierce": pierce,
        "breaks_pillars": breaks_pillars,
        "pillar_cd": 0,
        "homing_rate": homing_rate,
    }


def _spawn_random_meteor_warning(game):
    margin_x = LAVA_BORDER + 75
    margin_y = LAVA_BORDER + 75
    player = game.player

    px, py = player["x"], player["y"]
    vx, vy = player.get("vx", 0.0), player.get("vy", 0.0)

    # Predicción moderada para presionar la ruta sin caer clavado en el centro exacto
    lead_frames = 24.0
    pred_x = px + vx * lead_frames
    pred_y = py + vy * lead_frames

    min_spacing = 74.0
    warnings = getattr(game, "meteor_warnings", ())
    near_player_roll = random.random() < 0.75

    best_pos = None
    for _ in range(16):
        if near_player_roll:
            ang = random.random() * math.tau
            dist = random.uniform(26.0, 68.0)
            mx = pred_x + math.cos(ang) * dist
            my = pred_y + math.sin(ang) * dist

            if math.hypot(mx - px, my - py) < 18.0:
                mx += math.cos(ang) * 22.0
                my += math.sin(ang) * 22.0
        else:
            mx = random.uniform(margin_x, WIDTH - margin_x)
            my = random.uniform(margin_y, HEIGHT - margin_y)

        mx = max(margin_x, min(WIDTH - margin_x, mx))
        my = max(margin_y, min(HEIGHT - margin_y, my))

        too_close = any(
            math.hypot(mx - mw["x"], my - mw["y"]) < min_spacing
            for mw in warnings
        )
        best_pos = (mx, my)
        if not too_close:
            break

    if best_pos is None:
        best_pos = (
            max(margin_x, min(WIDTH - margin_x, px + 48.0)),
            max(margin_y, min(HEIGHT - margin_y, py)),
        )

    if hasattr(game, "spawn_meteor_warning"):
        game.spawn_meteor_warning(best_pos[0], best_pos[1])


def _actualizar_arqueros_dorados(game, player, obstacles=()):
    archers = getattr(game, "golden_archers", None)
    if archers is None:
        return

    for ar in archers:
        dx = player["x"] - ar["x"]
        dy = player["y"] - ar["y"]
        dist = math.hypot(dx, dy)
        aim = calcular_intercepcion(ar["x"], ar["y"], 5.4, player, lead_blend=0.6)
        ar["angle"] = aim

        if dist > 270:
            ar["x"] += math.cos(aim) * ar["speed"]
            ar["y"] += math.sin(aim) * ar["speed"]
        elif dist < 140:
            ar["x"] -= math.cos(aim) * (ar["speed"] * 0.75)
            ar["y"] -= math.sin(aim) * (ar["speed"] * 0.75)

        ar["x"] = max(LAVA_BORDER + ar["r"], min(WIDTH - LAVA_BORDER - ar["r"], ar["x"]))
        ar["y"] = max(LAVA_BORDER + ar["r"], min(HEIGHT - LAVA_BORDER - ar["r"], ar["y"]))
        resolver_colision_circulo_rects(ar, obstacles)

        ar["cd"] -= 1
        if ar["cd"] <= 0:
            game.enemy_projectiles.append(
                _crear_proyectil(
                    "golden_arrow",
                    ar["x"] + math.cos(aim) * 18,
                    ar["y"] + math.sin(aim) * 18,
                    aim,
                    5.4,
                    6.0,
                    115,
                    12,
                    pierce=False,
                )
            )
            game.audio.play("enemy_shot")
            ar["cd"] = 95


def actualizar_enemigos(game, player, obstacles=()):
    for gd in game.guards:
        prev_x = gd["x"]
        gd["x"] += gd["vx"]
        if gd["x"] < gd["min_x"] or gd["x"] > gd["max_x"]:
            gd["vx"] *= -1
        if resolver_colision_circulo_rects(gd, obstacles) and abs(gd["x"] - prev_x) < 0.2:
            gd["vx"] *= -1
        aim = calcular_intercepcion(gd["x"], gd["y"], 4.5, player, lead_blend=0.55)
        gd["angle"] = aim
        gd["cd"] -= 1
        if gd["cd"] <= 0 and math.hypot(player["x"] - gd["x"], player["y"] - gd["y"]) < 460:
            game.enemy_projectiles.append(
                _crear_proyectil("baton", gd["x"], gd["y"], aim, 4.5, 6, 85, 13, pierce=False)
            )
            game.audio.play("enemy_shot")
            gd["cd"] = 115

    for mn in game.miners:
        ang = math.atan2(player["y"] - mn["y"], player["x"] - mn["x"])
        mn["angle"] = ang
        dist = math.hypot(player["x"] - mn["x"], player["y"] - mn["y"])
        if 45 < dist < 480:
            mn["x"] += math.cos(ang) * mn["speed"]
            mn["y"] += math.sin(ang) * mn["speed"]
        resolver_colision_circulo_rects(mn, obstacles)
        mn["cd"] -= 1
        if dist < 185 and mn["cd"] <= 0:
            aim = calcular_intercepcion(mn["x"], mn["y"], 3.9, player, lead_blend=0.45)
            game.enemy_projectiles.append(
                _crear_proyectil(
                    "pick",
                    mn["x"] + math.cos(aim) * 16,
                    mn["y"] + math.sin(aim) * 16,
                    aim,
                    3.9,
                    6,
                    55,
                    10,
                    pierce=False,
                )
            )
            game.audio.play("enemy_shot")
            mn["cd"] = 95

    _actualizar_arqueros_dorados(game, player, obstacles)

    b = game.boss
    if not b:
        return

    b["tremor_x"] = 0.0
    b["tremor_y"] = 0.0
    if b["invuln"] > 0:
        b["invuln"] -= 1
    if b.get("meteor_cooldown", 0) > 0:
        b["meteor_cooldown"] -= 1

    # Retiro de 5 segundos en Fase 1
    if b.get("retreat_active"):
        b["invuln"] = max(b["invuln"], 4)
        b["retreat_timer"] -= 1
        if b["retreat_timer"] <= 0:
            b["retreat_active"] = False
            b["x"] = b["target_x"]
            b["y"] = -55.0
            b["cd"] = 55
            game.trigger_shake(magnitude=10.0, duration=12)
            game.audio.play("boss_jump")
            game.message = "¡Rey Zarek ha vuelto! Los arqueros dorados siguen activos."
        return

    if not b["phase_two_triggered"] and b["hp"] <= b["max_hp"] * 0.5:
        b["phase_two_triggered"] = True
        b["phase_two"] = True
        b["retreat_active"] = False
        b["retreat_timer"] = 0
        b["jump_phase"] = "none"
        b["meteor_phase"] = "none"
        b["meteor_cooldown"] = FPS * 5
        b["burst_queue"] = 0
        b["stream_active"] = False
        b["stream_charging"] = True
        b["stream_charge_total"] = FPS * 2
        b["stream_charge_timer"] = FPS * 2
        b["stream_pending_shots"] = 56
        base_aim = math.atan2(player["y"] - b["y"], player["x"] - b["x"])
        cross = base_aim - math.atan2(player["y"] - HEIGHT / 2, player["x"] - WIDTH / 2)
        b["stream_pending_turn_dir"] = 1 if math.sin(cross) >= 0 else -1
        b["angle"] = base_aim
        game.rage_banner_timer = 135
        game.lava_flash_timer = 32
        game.trigger_shake(magnitude=20.0, duration=30)
        game.spawn_shockwave(
            b["x"], b["y"], max_radius=260, color=(255, 56, 48), width=10, speed=8.8
        )
        try:
            game.audio.play("boss_slam")
        except Exception:
            game.audio.play("boss_jump")
        game.message = "¡Fase 2! Rey Zarek enfurecido."

    low_hp = b["phase_two"]
    royal_lead = 0.86 if low_hp else 0.78
    royal_speed = 6.9 if low_hp else 6.1
    ang = calcular_intercepcion(
        b["x"], b["y"], royal_speed, player, lead_blend=royal_lead, max_lead_time=46.0
    )
    if not b["stream_active"] and not b["stream_charging"] and b.get("meteor_phase") == "none":
        b["angle"] = ang

    if b.get("meteor_phase") == "ascend":
        b["invuln"] = max(b["invuln"], 4)
        b["y"] -= 14.0
        if b["y"] < -60.0:
            b["meteor_phase"] = "raining"
            b["meteor_timer"] = METEOR_RAIN_DURATION
            b["meteor_spawn_cd"] = 0
            game.message = "¡Lluvia de fuego! Esquiva los meteoros."
        return
    elif b.get("meteor_phase") == "raining":
        b["invuln"] = max(b["invuln"], 4)
        b["meteor_timer"] -= 1
        if b["meteor_spawn_cd"] <= 0:
            _spawn_random_meteor_warning(game)
            if len(game.meteor_warnings) < 3 and random.random() < 0.25:
                _spawn_random_meteor_warning(game)
            b["meteor_spawn_cd"] = METEOR_SPAWN_INTERVAL
        else:
            b["meteor_spawn_cd"] -= 1

        if b["meteor_timer"] <= 0:
            b["meteor_phase"] = "descend"
            b["x"] = b["target_x"]
            b["y"] = -55.0
        return
    elif b.get("meteor_phase") == "descend":
        b["invuln"] = max(b["invuln"], 4)
        b["y"] += 12.0
        if b["y"] >= b["target_y"]:
            b["y"] = b["target_y"]
            b["meteor_phase"] = "none"
            b["meteor_cooldown"] = FPS * 11
            b["cd"] = 58
            game.trigger_shake(magnitude=12.0, duration=14)
            game.audio.play("boss_slam")
        return

    if b["entering"]:
        b["x"] += (b["target_x"] - b["x"]) * 0.12
        b["y"] += (b["target_y"] - b["y"]) * 0.12
        b["entry_timer"] -= 1
        if b["entry_timer"] <= 0:
            b["x"], b["y"] = b["target_x"], b["target_y"]
            b["entering"] = False
            game.message = "Rey Zarek en el centro."
    elif b["stream_charging"]:
        b["stream_charge_timer"] -= 1
        charge_progress = 1.0 - max(0, b["stream_charge_timer"]) / max(
            1, b["stream_charge_total"]
        )
        amp = 5.0 + charge_progress * 6.5
        b["tremor_x"] = math.sin(game.time * 1.9) * amp
        b["tremor_y"] = math.cos(game.time * 2.3) * amp * 0.85
        target_ang = math.atan2(player["y"] - b["y"], player["x"] - b["x"])
        b["angle"] = _girar_angulo(b["angle"], target_ang, 0.04)
        game.lava_flash_timer = max(game.lava_flash_timer, 3)

        if game.time % 6 == 0:
            game.spawn_particles(
                b["x"] + math.cos(b["angle"]) * 28,
                b["y"] + math.sin(b["angle"]) * 28,
                (255, 72, 48),
                4,
            )

        if b["stream_charge_timer"] <= 0:
            b["stream_charging"] = False
            b["tremor_x"] = 0.0
            b["tremor_y"] = 0.0
            b["stream_active"] = True
            b["stream_shots_left"] = b["stream_pending_shots"]
            b["stream_timer"] = 0
            b["stream_angle"] = math.atan2(player["y"] - b["y"], player["x"] - b["x"])
            b["stream_turn_dir"] = b["stream_pending_turn_dir"]
            game.trigger_shake(magnitude=14.0, duration=14)
            game.audio.play("boss_jump")
    elif b["stream_active"]:
        anchor_x = b["target_x"] + math.cos(game.time * 0.025) * 18
        anchor_y = b["target_y"] + math.sin(game.time * 0.03) * 14
        b["x"] += (anchor_x - b["x"]) * 0.05
        b["y"] += (anchor_y - b["y"]) * 0.05

        target_ang = math.atan2(player["y"] - b["y"], player["x"] - b["x"])
        b["stream_angle"] = _girar_angulo(b["stream_angle"], target_ang, 0.042)
        b["stream_angle"] += b["stream_turn_dir"] * 0.017
        b["angle"] = b["stream_angle"]

        if b["stream_timer"] <= 0 and b["stream_shots_left"] > 0:
            for spread in (-0.075, 0.0, 0.075):
                shot_ang = b["stream_angle"] + spread
                game.enemy_projectiles.append(
                    _crear_proyectil(
                        "fire_stream",
                        b["x"] + math.cos(shot_ang) * 36,
                        b["y"] + math.sin(shot_ang) * 36,
                        shot_ang,
                        5.7,
                        8.8 if spread == 0.0 else 7.2,
                        125,
                        12,
                        pierce=True,
                    )
                )
            game.audio.play("enemy_shot")
            b["stream_shots_left"] -= 1
            b["stream_timer"] = 3
        else:
            b["stream_timer"] -= 1

        if b["stream_shots_left"] <= 0:
            b["stream_active"] = False
            b["cd"] = 66
    elif b["jump_phase"] == "warn":
        b["jump_timer"] -= 1
        total_warn = max(1, b.get("jump_total_timer", 52))
        progress = 1.0 - max(0, b["jump_timer"]) / total_warn
        b["jump_height"] = math.sin(progress * math.pi * 0.5) * 18
        if b["jump_timer"] <= 0:
            b["jump_phase"] = "air"
            b["jump_timer"] = 30
            b["jump_start_x"], b["jump_start_y"] = b["x"], b["y"]
            game.audio.play("boss_jump")
    elif b["jump_phase"] == "air":
        total = 30
        progress = 1 - b["jump_timer"] / total
        b["x"] = b["jump_start_x"] + (b["jump_x"] - b["jump_start_x"]) * progress
        b["y"] = b["jump_start_y"] + (b["jump_y"] - b["jump_start_y"]) * progress
        b["jump_height"] = math.sin(progress * math.pi) * 125
        b["jump_timer"] -= 1
        if b["jump_timer"] <= 0:
            b["x"], b["y"] = b["jump_x"], b["jump_y"]
            b["jump_height"] = 0.0
            b["jump_phase"] = "land"
            b["jump_timer"] = 14
            game.spawn_shockwave(
                b["x"], b["y"], max_radius=190, color=(255, 82, 66), width=8, speed=7.2
            )
            game.spawn_shockwave(
                b["x"],
                b["y"],
                max_radius=130,
                color=(255, 210, 90),
                width=4,
                speed=4.8,
                alpha=170,
            )
            game.trigger_shake(magnitude=18.0, duration=28)
            game.lava_flash_timer = 18
            game.audio.play("boss_slam")
            game.spawn_particles(b["x"], b["y"], (255, 77, 77), 48)
            game.damage_pillars_in_radius(b["x"], b["y"], b["jump_radius"] + 34, dmg=2)

            if low_hp:
                game.spawn_fire_zone(b["x"], b["y"], radius=b["jump_radius"] * 0.46)

            slam_dmg = BOSS_SLAM_DAMAGE_P2 if low_hp else BOSS_SLAM_DAMAGE
            if (
                math.hypot(player["x"] - b["x"], player["y"] - b["y"])
                <= b["jump_radius"] + player["r"] * 0.5
            ):
                game.damage_player(
                    slam_dmg,
                    "¡El aplastamiento del Rey Zarek fue devastador!",
                    ignore_invuln=True,
                    play_hurt_sound=False,
                )
    elif b["jump_phase"] == "land":
        b["jump_timer"] -= 1
        if b["jump_timer"] <= 0:
            b["jump_phase"] = "none"
            b["cd"] = 66 if low_hp else 84
    else:
        if b["burst_queue"] > 0:
            b["burst_timer"] -= 1
            if b["burst_timer"] <= 0:
                burst_ang = calcular_intercepcion(
                    b["x"], b["y"], royal_speed, player, lead_blend=royal_lead, max_lead_time=44.0
                )
                game.enemy_projectiles.append(
                    _crear_proyectil(
                        "royal",
                        b["x"] + math.cos(burst_ang) * 32,
                        b["y"] + math.sin(burst_ang) * 32,
                        burst_ang,
                        royal_speed,
                        7.5,
                        120,
                        14,
                        pierce=True,
                    )
                )
                game.audio.play("enemy_shot")
                b["burst_queue"] -= 1
                b["burst_timer"] = 8 if low_hp else 11

        anchor_x = b["target_x"] + math.cos(game.time * 0.03) * 28
        anchor_y = b["target_y"] + math.sin(game.time * 0.04) * 20
        b["x"] += (anchor_x - b["x"]) * 0.06
        b["y"] += (anchor_y - b["y"]) * 0.06

        b["cd"] -= 1
        if b["cd"] <= 0:
            # 5.º ataque de cada ciclo en Fase 1 (se repite en Fase 1, nunca en Fase 2)
            if not low_hp and b["attack_index"] % 5 == 4:
                b["attack_index"] += 1
                b["retreat_active"] = True
                b["retreat_timer"] = b.get("retreat_duration", FPS * 5)
                b["invuln"] = b["retreat_timer"] + 10
                game.golden_archers = _crear_arqueros_dorados(b)
                for ar in game.golden_archers:
                    game.spawn_particles(ar["x"], ar["y"], (255, 215, 0), 22)
                game.spawn_particles(b["x"], b["y"], (255, 215, 0), 28)
                game.audio.play("wave_spawn")
                game.message = "¡Rey Zarek se retira 5s! 2 arqueros dorados en el centro."
                b["x"] = -200.0
                b["y"] = -200.0
                return

            if low_hp and b.get("meteor_cooldown", 0) <= 0 and b["attack_index"] % 3 == 2:
                b["attack_index"] += 1
                b["meteor_phase"] = "ascend"
                b["invuln"] = 6
                game.audio.play("boss_jump")
                game.message = "¡Rey Zarek asciende para invocar meteoros!"
                return

            pattern = b["attack_index"] % (5 if low_hp else 4)
            b["attack_index"] += 1

            if pattern == 0:
                fan_spread = 0.25 if low_hp else 0.32
                for offset in (-fan_spread * 2, -fan_spread, 0.0, fan_spread, fan_spread * 2):
                    a = ang + offset
                    game.enemy_projectiles.append(
                        _crear_proyectil(
                            "royal",
                            b["x"] + math.cos(a) * 38,
                            b["y"] + math.sin(a) * 38,
                            a,
                            royal_speed - 0.4,
                            7.5,
                            120,
                            15,
                            pierce=True,
                        )
                    )
                game.audio.play("enemy_shot")
                b["cd"] = 58 if low_hp else 76
            elif pattern == 1:
                count = 10 if low_hp else 8
                for k in range(count):
                    a = (math.tau * k) / count + game.time * 0.05
                    game.enemy_projectiles.append(
                        _crear_proyectil(
                            "ring",
                            b["x"] + math.cos(a) * 30,
                            b["y"] + math.sin(a) * 30,
                            a,
                            5.0 if low_hp else 4.4,
                            7,
                            115,
                            14,
                            pierce=True,
                        )
                    )
                game.audio.play("enemy_shot")
                b["cd"] = 68 if low_hp else 88
            elif pattern == 2:
                jump_frames = 44 if low_hp else 52
                b["jump_phase"] = "warn"
                b["jump_timer"] = jump_frames
                b["jump_total_timer"] = jump_frames
                pred_x = player["x"] + player.get("vx", 0.0) * 22
                pred_y = player["y"] + player.get("vy", 0.0) * 22
                b["jump_x"] = max(
                    LAVA_BORDER + 75, min(WIDTH - LAVA_BORDER - 75, pred_x)
                )
                b["jump_y"] = max(
                    LAVA_BORDER + 75, min(HEIGHT - LAVA_BORDER - 75, pred_y)
                )
                game.message = "¡Salto del Rey!"
            elif pattern == 3:
                seismic_speed = 5.2 if low_hp else 4.6
                seismic_ang = calcular_intercepcion(
                    b["x"], b["y"], seismic_speed, player, lead_blend=0.78, max_lead_time=44.0
                )
                game.enemy_projectiles.append(
                    _crear_proyectil(
                        "seismic",
                        b["x"] + math.cos(seismic_ang) * 38,
                        b["y"] + math.sin(seismic_ang) * 38,
                        seismic_ang,
                        seismic_speed,
                        13,
                        105,
                        18,
                        pierce=True,
                        breaks_pillars=True,
                        homing_rate=0.024 if low_hp else 0.018,
                    )
                )
                game.audio.play("boss_jump")
                game.message = "¡Onda sísmica!"
                b["cd"] = 76 if low_hp else 98
            else:
                b["burst_queue"] = 4 if low_hp else 3
                b["burst_timer"] = 0
                b["cd"] = 72 if low_hp else 92

    b["x"] = max(LAVA_BORDER + b["r"], min(WIDTH - LAVA_BORDER - b["r"], b["x"]))
    b["y"] = max(-80.0, min(HEIGHT - LAVA_BORDER - b["r"], b["y"]))
    if b["jump_phase"] != "air" and b.get("meteor_phase") == "none":
        resolver_colision_circulo_rects(b, obstacles)


def dibujar_guardia(target, gd):
    cx, cy = int(gd["x"]), int(gd["y"])
    ex = cx + math.cos(gd["angle"]) * 26
    ey = cy + math.sin(gd["angle"]) * 26
    pygame.draw.line(target, (201, 209, 217), (cx, cy), (ex, ey), 4)
    pygame.draw.circle(target, (48, 54, 61), (cx, cy), gd["r"])
    pygame.draw.circle(target, (139, 148, 158), (cx, cy), gd["r"], 2)
    pygame.draw.arc(target, (210, 153, 34), (cx - 11, cy - 13, 22, 22), 0, math.pi, 6)


def dibujar_minero(target, mn):
    cx, cy = int(mn["x"]), int(mn["y"])
    ex = cx + math.cos(mn["angle"]) * 23
    ey = cy + math.sin(mn["angle"]) * 23
    pygame.draw.line(target, (201, 154, 91), (cx, cy), (ex, ey), 3)
    pygame.draw.circle(target, (184, 115, 51), (cx, cy), mn["r"])
    pygame.draw.arc(target, (227, 179, 65), (cx - 10, cy - 13, 20, 20), 0, math.pi, 5)
    pygame.draw.rect(target, (255, 243, 161), (cx + 5, cy - 10, 5, 4))


def dibujar_arquero_dorado(target, ar):
    cx, cy = int(ar["x"]), int(ar["y"])
    ex = cx + math.cos(ar["angle"]) * 26
    ey = cy + math.sin(ar["angle"]) * 26
    pygame.draw.line(target, (255, 224, 102), (cx, cy), (ex, ey), 4)
    pygame.draw.circle(target, (166, 124, 24), (cx, cy), ar["r"])
    pygame.draw.circle(target, (255, 215, 0), (cx, cy), ar["r"], 2)
    pygame.draw.arc(target, (255, 243, 161), (cx - 11, cy - 13, 22, 22), 0, math.pi, 5)
    bar_w = 28
    hp_ratio = max(0.0, ar["hp"] / max(1, ar.get("max_hp", 5)))
    pygame.draw.rect(target, (13, 17, 23), (cx - bar_w // 2, cy - ar["r"] - 11, bar_w, 5))
    pygame.draw.rect(
        target,
        (255, 215, 0),
        (cx - bar_w // 2, cy - ar["r"] - 11, int(bar_w * hp_ratio), 5),
    )


def dibujar_zarek(target, boss, font_bar):
    if not boss or boss.get("retreat_active"):
        return
    if boss.get("meteor_phase") == "raining":
        bar_w = 340
        bar_x = (WIDTH - bar_w) // 2
        bar_y = 54
        pygame.draw.rect(target, (13, 17, 23), (bar_x - 2, bar_y - 2, bar_w + 4, 20))
        pygame.draw.rect(
            target,
            (218, 54, 51),
            (bar_x, bar_y, int(bar_w * max(0, boss["hp"] / boss["max_hp"])), 16),
        )
        pygame.draw.rect(target, (255, 215, 0), (bar_x, bar_y, bar_w, 16), 2)
        label = font_bar.render(
            f"REY ZAREK [LLUVIA DE FUEGO]: {max(0, boss['hp'])} / {boss['max_hp']}",
            True,
            (255, 255, 255),
        )
        target.blit(label, (WIDTH // 2 - label.get_width() // 2, bar_y + 1))
        return

    if boss["jump_phase"] in ("warn", "air"):
        total_warn = max(1, boss.get("jump_total_timer", 52))
        progress = (
            1.0 - max(0, boss["jump_timer"]) / total_warn
            if boss["jump_phase"] == "warn"
            else 1.0
        )
        alpha = int((0.18 + progress * 0.28) * 255)
        rad = int(boss["jump_radius"])
        overlay = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(overlay, (248, 81, 73, alpha), (rad + 4, rad + 4), rad)
        pygame.draw.circle(overlay, (255, 77, 77, 255), (rad + 4, rad + 4), rad, 4)
        target.blit(
            overlay, (int(boss["jump_x"]) - rad - 4, int(boss["jump_y"]) - rad - 4)
        )

    cx = int(boss["x"] + boss.get("tremor_x", 0.0))
    cy = int(boss["y"] + boss.get("tremor_y", 0.0))
    shadow = pygame.Surface((64, 28), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 105), (0, 0, 64, 28))
    target.blit(shadow, (int(boss["x"]) - 32, int(boss["y"]) + 4))

    if boss.get("phase_two"):
        pulse_r = int(boss["r"] + 12 + math.sin(pygame.time.get_ticks() * 0.02) * 5)
        pygame.draw.circle(target, (255, 59, 48), (cx, int(cy - boss["jump_height"])), pulse_r, 3)

    by = int(cy - boss["jump_height"])
    pygame.draw.ellipse(target, (122, 32, 48), (cx - 28, by - 4, 56, 44))

    staff_x = cx + math.cos(boss["angle"]) * 48
    staff_y = by + math.sin(boss["angle"]) * 48
    pygame.draw.line(target, (210, 153, 34), (cx, by), (staff_x, staff_y), 4)
    pygame.draw.circle(target, (255, 215, 0), (int(staff_x), int(staff_y)), 6)

    if boss["has_phone"]:
        px = cx + math.cos(boss["angle"]) * 28
        py = by - 18 + math.sin(boss["angle"]) * 12
        draw_rotated_rect(
            target, (31, 111, 235), (px, py), (12, 19), boss["angle"], (121, 192, 255), 2
        )

    face_col = (255, 243, 161) if boss["invuln"] > 0 else (230, 184, 156)
    pygame.draw.circle(target, face_col, (cx, by), 21)
    pygame.draw.circle(target, (140, 93, 67), (cx, by), 21, 2)

    if boss.get("stream_charging") or boss.get("phase_two"):
        charge_ratio = (
            1.0 - max(0, boss["stream_charge_timer"]) / max(1, boss["stream_charge_total"])
            if boss.get("stream_charging")
            else 0.45
        )
        red_alpha = int(min(210, 75 + charge_ratio * 135))
        red_surf = pygame.Surface((68, 68), pygame.SRCALPHA)
        pygame.draw.circle(red_surf, (235, 28, 28, red_alpha), (34, 34), 26)
        target.blit(red_surf, (cx - 34, by - 34))

    pygame.draw.circle(target, (31, 35, 40), (cx - 7, by - 3), 3)
    pygame.draw.circle(target, (31, 35, 40), (cx + 7, by - 3), 3)

    crown = [
        (cx - 16, by - 15),
        (cx - 13, by - 30),
        (cx - 4, by - 21),
        (cx, by - 33),
        (cx + 4, by - 21),
        (cx + 13, by - 30),
        (cx + 16, by - 15),
    ]
    pygame.draw.polygon(target, (255, 215, 0), crown)

    if boss.get("stream_charging"):
        secs = max(0.1, boss["stream_charge_timer"] / FPS)
        charge_txt = font_bar.render(f"CARGANDO {secs:.1f}s", True, (255, 110, 96))
        target.blit(charge_txt, (cx - charge_txt.get_width() // 2, by - 54))

    bar_w = 340
    bar_x = (WIDTH - bar_w) // 2
    bar_y = 54
    pygame.draw.rect(target, (13, 17, 23), (bar_x - 2, bar_y - 2, bar_w + 4, 20))
    pygame.draw.rect(
        target,
        (218, 54, 51),
        (bar_x, bar_y, int(bar_w * max(0, boss["hp"] / boss["max_hp"])), 16),
    )
    pygame.draw.rect(target, (255, 215, 0), (bar_x, bar_y, bar_w, 16), 2)
    fase_tag = " [FURIOSO]" if boss.get("phase_two") else ""
    label = font_bar.render(
        f"REY ZAREK{fase_tag}: {max(0, boss['hp'])} / {boss['max_hp']}",
        True,
        (255, 255, 255),
    )
    target.blit(label, (WIDTH // 2 - label.get_width() // 2, bar_y + 1))