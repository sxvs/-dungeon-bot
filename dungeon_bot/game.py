import random

CLASSES = {
    "Воин":   {"hp": 130, "atk": 13, "def": 9,  "emoji": "⚔️", "desc": "Высокий HP и защита"},
    "Маг":    {"hp": 75,  "atk": 20, "def": 4,  "emoji": "🔮", "desc": "Огромный урон, хрупкий"},
    "Лучник": {"hp": 100, "atk": 15, "def": 6,  "emoji": "🏹", "desc": "Шанс крита, баланс"},
}

MONSTERS = [
    {"name": "Крыса",        "hp": 18,  "atk": 5,  "def": 1,  "xp": 12,  "gold": (1, 6),   "emoji": "🐀"},
    {"name": "Гоблин",       "hp": 28,  "atk": 8,  "def": 2,  "xp": 22,  "gold": (3, 12),  "emoji": "👺"},
    {"name": "Скелет",       "hp": 40,  "atk": 11, "def": 4,  "xp": 38,  "gold": (6, 18),  "emoji": "💀"},
    {"name": "Орк",          "hp": 55,  "atk": 15, "def": 6,  "xp": 60,  "gold": (10, 25), "emoji": "👹"},
    {"name": "Тролль",       "hp": 80,  "atk": 19, "def": 9,  "xp": 90,  "gold": (15, 35), "emoji": "🧌"},
    {"name": "Вампир",       "hp": 100, "atk": 24, "def": 11, "xp": 120, "gold": (18, 45), "emoji": "🧛"},
    {"name": "Дракон",       "hp": 140, "atk": 30, "def": 15, "xp": 175, "gold": (28, 65), "emoji": "🐉"},
    {"name": "Демон",        "hp": 180, "atk": 36, "def": 18, "xp": 230, "gold": (35, 80), "emoji": "😈"},
]

BOSSES = {
    5:  {"name": "Страж Склепа",    "hp": 120, "atk": 22, "def": 12, "xp": 250, "gold": (40, 70),   "emoji": "💂", "is_boss": True},
    10: {"name": "Некромант",       "hp": 190, "atk": 30, "def": 16, "xp": 420, "gold": (60, 110),  "emoji": "🧙", "is_boss": True},
    15: {"name": "Повелитель Тьмы", "hp": 280, "atk": 40, "def": 20, "xp": 700, "gold": (90, 170),  "emoji": "👑", "is_boss": True},
    20: {"name": "Древний Дракон",  "hp": 380, "atk": 52, "def": 26, "xp": 1000,"gold": (130, 250), "emoji": "🐲", "is_boss": True},
}

LOOT_TABLE = [
    {"name": "Ржавый меч",      "itype": "weapon", "atk": 4,  "def_": 0,  "hp_bon": 0,  "rarity": "common"},
    {"name": "Деревянный щит",  "itype": "armor",  "atk": 0,  "def_": 4,  "hp_bon": 0,  "rarity": "common"},
    {"name": "Кожаная броня",   "itype": "armor",  "atk": 0,  "def_": 6,  "hp_bon": 15, "rarity": "common"},
    {"name": "Длинный меч",     "itype": "weapon", "atk": 8,  "def_": 0,  "hp_bon": 0,  "rarity": "uncommon"},
    {"name": "Железный щит",    "itype": "armor",  "atk": 0,  "def_": 8,  "hp_bon": 0,  "rarity": "uncommon"},
    {"name": "Кольчуга",        "itype": "armor",  "atk": 0,  "def_": 11, "hp_bon": 25, "rarity": "uncommon"},
    {"name": "Рунный клинок",   "itype": "weapon", "atk": 14, "def_": 0,  "hp_bon": 0,  "rarity": "rare"},
    {"name": "Магический посох","itype": "weapon", "atk": 18, "def_": 0,  "hp_bon": 0,  "rarity": "rare"},
    {"name": "Драконья броня",  "itype": "armor",  "atk": 0,  "def_": 16, "hp_bon": 40, "rarity": "epic"},
    {"name": "Меч Теней",       "itype": "weapon", "atk": 24, "def_": 0,  "hp_bon": 0,  "rarity": "epic"},
    {"name": "Зелье здоровья",  "itype": "potion", "atk": 0,  "def_": 0,  "hp_bon": 50, "rarity": "common"},
    {"name": "Большое зелье",   "itype": "potion", "atk": 0,  "def_": 0,  "hp_bon": 100,"rarity": "uncommon"},
]

RARITY_COLORS = {
    "common": "#9e9e9e",
    "uncommon": "#4caf50",
    "rare": "#2196f3",
    "epic": "#9c27b0",
}


def pick_monster(floor):
    max_idx = min(floor - 1, len(MONSTERS) - 1)
    pool = MONSTERS[:max_idx + 1]
    m = random.choice(pool).copy()
    scale = 1 + (floor - 1) * 0.12
    m["hp"]  = int(m["hp"]  * scale)
    m["atk"] = int(m["atk"] * scale)
    m["def"] = int(m["def"] * scale)
    m["is_boss"] = False
    return m


def pick_boss(floor):
    return BOSSES[floor].copy()


def calc_damage(atk, def_, crit_chance=0.0):
    raw = max(1, atk - def_ // 2)
    dmg = random.randint(max(1, raw - 3), raw + 4)
    crit = random.random() < crit_chance
    if crit:
        dmg = int(dmg * 1.8)
    return dmg, crit


def xp_for_level(level):
    return int(100 * (1.5 ** (level - 1)))


def check_levelup(p: dict):
    msgs = []
    while p["xp"] >= p["xp_needed"]:
        p["xp"] -= p["xp_needed"]
        p["level"] += 1
        p["xp_needed"] = xp_for_level(p["level"])
        p["max_hp"] += 18
        p["hp"] = p["max_hp"]
        p["attack"] += 3
        p["defense"] += 2
        msgs.append({"level": p["level"], "msg": f"Уровень {p['level']}! +18 HP, +3 ATK, +2 DEF"})
    return p, msgs


def roll_loot(floor):
    chance = 0.45 + floor * 0.015
    if random.random() < chance:
        weights = {"common": 50, "uncommon": 30, "rare": 15, "epic": 5}
        if floor < 5:
            weights["rare"] = 5
            weights["epic"] = 0
        pool = [i for i in LOOT_TABLE]
        w = [weights.get(i["rarity"], 10) for i in pool]
        return random.choices(pool, weights=w, k=1)[0].copy()
    return None
