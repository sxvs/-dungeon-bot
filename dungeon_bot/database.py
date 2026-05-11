import sqlite3
from config import DATABASE


def conn():
    c = sqlite3.connect(DATABASE)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with conn() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS players (
            user_id     INTEGER PRIMARY KEY,
            name        TEXT,
            class       TEXT,
            level       INTEGER DEFAULT 1,
            xp          INTEGER DEFAULT 0,
            xp_needed   INTEGER DEFAULT 100,
            hp          INTEGER,
            max_hp      INTEGER,
            attack      INTEGER,
            defense     INTEGER,
            gold        INTEGER DEFAULT 0,
            floor       INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS inventory (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            name        TEXT,
            itype       TEXT,
            atk         INTEGER DEFAULT 0,
            def_        INTEGER DEFAULT 0,
            hp_bon      INTEGER DEFAULT 0,
            equipped    INTEGER DEFAULT 0
        );
        """)


def get_player(user_id):
    with conn() as db:
        row = db.execute("SELECT * FROM players WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def create_player(user_id, name, cls, hp, max_hp, atk, def_):
    with conn() as db:
        db.execute(
            "INSERT OR IGNORE INTO players (user_id,name,class,hp,max_hp,attack,defense) VALUES (?,?,?,?,?,?,?)",
            (user_id, name, cls, hp, max_hp, atk, def_)
        )


def update_player(user_id, **kwargs):
    if not kwargs:
        return
    fields = ", ".join(f"{k}=?" for k in kwargs)
    vals = list(kwargs.values()) + [user_id]
    with conn() as db:
        db.execute(f"UPDATE players SET {fields} WHERE user_id=?", vals)


def get_inventory(user_id):
    with conn() as db:
        rows = db.execute("SELECT * FROM inventory WHERE user_id=?", (user_id,)).fetchall()
        return [dict(r) for r in rows]


def add_item(user_id, name, itype, atk=0, def_=0, hp_bon=0):
    with conn() as db:
        db.execute(
            "INSERT INTO inventory (user_id,name,itype,atk,def_,hp_bon) VALUES (?,?,?,?,?,?)",
            (user_id, name, itype, atk, def_, hp_bon)
        )


def equip_item(user_id, item_id, itype):
    with conn() as db:
        db.execute("UPDATE inventory SET equipped=0 WHERE user_id=? AND itype=?", (user_id, itype))
        db.execute("UPDATE inventory SET equipped=1 WHERE id=? AND user_id=?", (item_id, user_id))


def unequip_item(item_id, user_id):
    with conn() as db:
        db.execute("UPDATE inventory SET equipped=0 WHERE id=? AND user_id=?", (item_id, user_id))


def delete_item(item_id, user_id):
    with conn() as db:
        db.execute("DELETE FROM inventory WHERE id=? AND user_id=?", (item_id, user_id))
