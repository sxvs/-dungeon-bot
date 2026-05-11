import random
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import database as db
import game

app = FastAPI()

# Active battles per user
battles: dict = {}


# ─── Models ──────────────────────────────────────────────────────────────────

class CreateReq(BaseModel):
    user_id: int
    name: str
    cls: str

class PlayerReq(BaseModel):
    user_id: int

class ActionReq(BaseModel):
    user_id: int
    action: str  # attack | flee | potion

class EquipReq(BaseModel):
    user_id: int
    item_id: int
    itype: str
    currently_equipped: bool


# ─── Startup ─────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    db.init_db()


# ─── Static files ────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return FileResponse("frontend/index.html")

@app.get("/style.css")
async def css():
    return FileResponse("frontend/style.css")

@app.get("/app.js")
async def js():
    return FileResponse("frontend/app.js")


# ─── API ─────────────────────────────────────────────────────────────────────

@app.post("/api/player")
async def get_player(req: PlayerReq):
    p = db.get_player(req.user_id)
    if not p:
        return {"exists": False}
    inv = db.get_inventory(req.user_id)
    equipped = [i for i in inv if i["equipped"]]
    p["bonus_atk"] = sum(i["atk"] for i in equipped)
    p["bonus_def"] = sum(i["def_"] for i in equipped)
    return {"exists": True, "player": p}


@app.post("/api/create")
async def create_player(req: CreateReq):
    if req.cls not in game.CLASSES:
        raise HTTPException(400, "Invalid class")
    stats = game.CLASSES[req.cls]
    db.create_player(req.user_id, req.name, req.cls,
                     stats["hp"], stats["hp"], stats["atk"], stats["def"])
    p = db.get_player(req.user_id)
    return {"player": p}


@app.post("/api/explore")
async def explore(req: PlayerReq):
    p = db.get_player(req.user_id)
    if not p:
        raise HTTPException(404, "Player not found")

    floor = p["floor"]
    is_boss_floor = floor in game.BOSSES
    is_boss = is_boss_floor and random.random() < 0.18

    monster = game.pick_boss(floor) if is_boss else game.pick_monster(floor)
    battles[req.user_id] = monster.copy()

    return {"monster": monster, "player": p}


@app.post("/api/action")
async def action(req: ActionReq):
    p = db.get_player(req.user_id)
    if not p:
        raise HTTPException(404, "No player")
    if req.user_id not in battles:
        raise HTTPException(400, "No active battle")

    monster = battles[req.user_id]
    inv = db.get_inventory(req.user_id)
    equipped = [i for i in inv if i["equipped"]]
    bonus_atk = sum(i["atk"] for i in equipped)
    bonus_def = sum(i["def_"] for i in equipped)
    total_atk = p["attack"] + bonus_atk
    total_def = p["defense"] + bonus_def
    crit_chance = 0.15 if p["class"] == "Лучник" else 0.05

    result = {
        "action": req.action,
        "events": [],
        "player_hp": p["hp"],
        "monster_hp": monster["hp"],
        "combat_over": False,
        "victory": False,
        "death": False,
        "fled": False,
        "loot": None,
        "xp_gained": 0,
        "gold_gained": 0,
        "levelups": [],
        "floor_advance": False,
        "new_floor": p["floor"],
        "player": None,
    }

    # ── FLEE ──
    if req.action == "flee":
        if random.random() < 0.45:
            del battles[req.user_id]
            result["fled"] = True
            result["combat_over"] = True
            result["events"].append({"type": "flee", "msg": "Ты успешно сбежал!"})
        else:
            dmg, crit = game.calc_damage(monster["atk"], total_def)
            new_hp = p["hp"] - dmg
            result["events"].append({"type": "monster_hit", "dmg": dmg, "crit": crit,
                                      "msg": f"Не удалось сбежать! {monster['emoji']} ударил на {dmg}{'💥' if crit else ''}"})
            if new_hp <= 0:
                await _handle_death(req.user_id, p, result)
            else:
                db.update_player(req.user_id, hp=new_hp)
                result["player_hp"] = new_hp
        result["player"] = db.get_player(req.user_id)
        return result

    # ── POTION ──
    if req.action == "potion":
        potions = [i for i in inv if i["itype"] == "potion"]
        if not potions:
            result["events"].append({"type": "info", "msg": "Нет зелий!"})
            result["player"] = p
            return result
        potion = potions[0]
        heal = potion["hp_bon"]
        new_hp = min(p["max_hp"], p["hp"] + heal)
        db.update_player(req.user_id, hp=new_hp)
        db.delete_item(potion["id"], req.user_id)
        result["events"].append({"type": "heal", "heal": heal,
                                  "msg": f"🧪 Выпил зелье: +{heal} HP"})
        result["player_hp"] = new_hp

        # Monster retaliates
        dmg, crit = game.calc_damage(monster["atk"], total_def)
        new_hp2 = new_hp - dmg
        result["events"].append({"type": "monster_hit", "dmg": dmg, "crit": crit,
                                  "msg": f"{monster['emoji']} атаковал на {dmg}{'💥' if crit else ''}"})
        if new_hp2 <= 0:
            await _handle_death(req.user_id, p, result)
        else:
            db.update_player(req.user_id, hp=new_hp2)
            result["player_hp"] = new_hp2
        result["player"] = db.get_player(req.user_id)
        return result

    # ── ATTACK ──
    player_dmg, player_crit = game.calc_damage(total_atk, monster["def"], crit_chance)
    monster["hp"] -= player_dmg
    battles[req.user_id] = monster
    result["monster_hp"] = max(0, monster["hp"])
    result["events"].append({
        "type": "player_hit",
        "dmg": player_dmg,
        "crit": player_crit,
        "msg": f"Ты нанёс {player_dmg}{'💥 КРИТ!' if player_crit else ''} урона {monster['emoji']}"
    })

    if monster["hp"] <= 0:
        del battles[req.user_id]
        xp = monster["xp"]
        gold = random.randint(*monster["gold"])
        loot = game.roll_loot(p["floor"])

        p_dict = dict(p)
        p_dict["xp"] += xp
        p_dict["gold"] = p_dict.get("gold", 0) + gold
        p_dict, lvlups = game.check_levelup(p_dict)

        updates = {k: p_dict[k] for k in ("xp", "xp_needed", "level", "max_hp", "hp", "attack", "defense", "gold")}

        if loot:
            db.add_item(req.user_id, loot["name"], loot["itype"],
                        loot["atk"], loot["def_"], loot["hp_bon"])

        floor_advance = random.random() < 0.35
        if floor_advance:
            updates["floor"] = p["floor"] + 1
            result["new_floor"] = updates["floor"]
            result["floor_advance"] = True

        db.update_player(req.user_id, **updates)

        result["combat_over"] = True
        result["victory"] = True
        result["xp_gained"] = xp
        result["gold_gained"] = gold
        result["loot"] = loot
        result["levelups"] = lvlups
        result["player_hp"] = p_dict["hp"]
        result["events"].append({"type": "victory", "msg": f"Победа! +{xp} XP, +{gold}💰"})
    else:
        # Monster attacks back
        mon_dmg, mon_crit = game.calc_damage(monster["atk"], total_def)
        new_hp = p["hp"] - mon_dmg
        result["events"].append({
            "type": "monster_hit",
            "dmg": mon_dmg,
            "crit": mon_crit,
            "msg": f"{monster['emoji']} ударил на {mon_dmg}{'💥' if mon_crit else ''}"
        })
        if new_hp <= 0:
            await _handle_death(req.user_id, p, result)
        else:
            db.update_player(req.user_id, hp=new_hp)
            result["player_hp"] = new_hp

    result["player"] = db.get_player(req.user_id)
    return result


async def _handle_death(user_id, p, result):
    if user_id in battles:
        del battles[user_id]
    stats = game.CLASSES[p["class"]]
    db.update_player(user_id,
        hp=stats["hp"], max_hp=stats["hp"],
        attack=stats["atk"], defense=stats["def"],
        level=1, xp=0, xp_needed=100, floor=1
    )
    result["combat_over"] = True
    result["death"] = True
    result["player_hp"] = 0
    result["events"].append({"type": "death", "msg": "💀 Ты погиб! Начинаешь заново..."})


@app.get("/api/inventory/{user_id}")
async def get_inventory(user_id: int):
    inv = db.get_inventory(user_id)
    return {"inventory": inv}


@app.post("/api/equip")
async def equip(req: EquipReq):
    p = db.get_player(req.user_id)
    if not p:
        raise HTTPException(404)
    if req.currently_equipped:
        db.unequip_item(req.item_id, req.user_id)
    else:
        db.equip_item(req.user_id, req.item_id, req.itype)
    inv = db.get_inventory(req.user_id)
    return {"inventory": inv}


@app.post("/api/rest")
async def rest(req: PlayerReq):
    p = db.get_player(req.user_id)
    if not p:
        raise HTTPException(404)
    if p["hp"] >= p["max_hp"]:
        return {"healed": 0, "cost": 0, "player": p, "msg": "Ты уже полностью здоров!"}
    cost = max(5, p["floor"] * 3)
    if p["gold"] < cost:
        return {"healed": 0, "cost": cost, "player": p,
                "msg": f"Нужно {cost}💰 для отдыха. У тебя {p['gold']}💰"}
    heal = int(p["max_hp"] * 0.45)
    new_hp = min(p["max_hp"], p["hp"] + heal)
    db.update_player(req.user_id, hp=new_hp, gold=p["gold"] - cost)
    p2 = db.get_player(req.user_id)
    return {"healed": new_hp - p["hp"], "cost": cost, "player": p2,
            "msg": f"❤️ +{new_hp - p['hp']} HP (стоило {cost}💰)"}


# Mount static for any other assets
app.mount("/static", StaticFiles(directory="frontend"), name="static")
