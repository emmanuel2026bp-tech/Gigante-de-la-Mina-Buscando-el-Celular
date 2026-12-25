# constantes_3.py
WIDTH, HEIGHT = 1200, 700
FPS = 60
ROCK_COOLDOWN_FRAMES = 32
LAVA_BORDER = 52
LAVA_DAMAGE = 26
LAVA_BURN_INTERVAL = 18
BOSS_SLAM_DAMAGE = 75
BOSS_SLAM_DAMAGE_P2 = 100
BOSS_FIRE_ZONE_DURATION = FPS * 3
BOSS_FIRE_ZONE_DAMAGE = 14
BOSS_FIRE_ZONE_INTERVAL = 24

METEOR_DAMAGE = 42
METEOR_WARN_FRAMES = int(FPS * 1.35)
METEOR_RAIN_DURATION = int(FPS * 4.5)
METEOR_SPAWN_INTERVAL = 22
METEOR_IMPACT_RADIUS = 58

# Distancia mínima desde el spawn del jugador (115, 280) para que pueda salir el celular
PHONE_MIN_START_DIST = 460.0

CRATE_LAYOUT = [
    (290, 175), (560, 145), (890, 195),
    (340, 495), (670, 525), (975, 460),
    (600, 350),
    (475, 290), (745, 360), (1045, 240), (835, 555),
]

# Obstáculos extra exclusivos de la búsqueda inicial (desaparecen al salir Zarek)
SEARCH_OBSTACLE_LAYOUT = [
    (360, 315, 74, 42),
    (635, 225, 48, 76),
    (535, 455, 86, 40),
    (865, 325, 52, 82),
    (1080, 540, 72, 44),
]