"""Shopping lists: shared or private lists, items sorted by the walking route through the store.

config.yaml:
  shopping:
    default_lists: [Supermarket, Drugstore]   # created on first start only

Storage: SQLite in <DATA_DIR>/shopping.db.
- A list is shared (owner NULL, everyone with access) or private (owner = person).
- An item is one row per list and name: open = on the list, otherwise it shows under "recently bought".
  Adding the same name again re-opens that row.
- Every item gets a category (categories.json, word match, can be changed per item name). Each list has a
  route (order of categories) so open items appear in the order you walk through the store.
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import require_module
from app.core.config import Person
from app.core.module import AppContext, Module, Tool, ToolCall

CATEGORIES = ("produce", "bakery", "meat", "dairy", "frozen", "grains", "pantry", "snacks", "drinks",
              "household", "care", "pets", "garden", "other")
# neutral route templates (typical store layouts); lists without own route use "supermarket"
ROUTES = {
    "discounter": ["produce", "bakery", "meat", "dairy", "grains", "pantry", "snacks", "frozen", "drinks",
                   "household", "care", "pets", "garden", "other"],
    "supermarket": ["produce", "bakery", "meat", "dairy", "frozen", "grains", "pantry", "snacks", "drinks",
                    "household", "care", "pets", "garden", "other"],
    "drugstore": ["care", "household", "pets", "produce", "bakery", "meat", "dairy", "frozen", "grains",
                  "pantry", "snacks", "drinks", "garden", "other"],
}
_WORDS: dict[str, dict[str, str]] = json.loads(
    (Path(__file__).with_name("categories.json")).read_text(encoding="utf-8"))


def key(name: str) -> str:
    """Normalised item key: lower case, single spaces, umlauts kept."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", name).strip().lower())


def guess_category(name: str) -> str:
    """Exact word match first, then the longest known word contained in the name ("Vollmilch" -> dairy)."""
    k = key(name)
    for lang in ("de", "en"):
        if k in _WORDS[lang]:
            return _WORDS[lang][k]
    best = ("", "other")
    for lang in ("de", "en"):
        for w, cat in _WORDS[lang].items():
            if len(w) >= 4 and w in k and len(w) > len(best[0]):
                best = (w, cat)
    return best[1]


class ShoppingError(Exception):
    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status = status


class Store:
    """All database access. Synchronous and quick (local file), guarded by one lock."""

    def __init__(self, path: Path, default_lists: list[str]):
        self.con = sqlite3.connect(path, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.con.executescript("""
                CREATE TABLE IF NOT EXISTS lists (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, owner TEXT, icon TEXT,
                    route TEXT, template TEXT NOT NULL DEFAULT 'supermarket', pos REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY, list TEXT NOT NULL, key TEXT NOT NULL, name TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '', open INTEGER NOT NULL, pos REAL NOT NULL, bought REAL,
                    UNIQUE(list, key));
                CREATE TABLE IF NOT EXISTS item_category (key TEXT PRIMARY KEY, category TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
            """)
            if not self.con.execute("SELECT 1 FROM meta WHERE k='seeded'").fetchone():
                for i, name in enumerate(default_lists):
                    self.con.execute("INSERT INTO lists(id,name,owner,pos) VALUES (?,?,NULL,?)",
                                     (secrets.token_hex(6), name, i + 1))
                self.con.execute("INSERT INTO meta VALUES ('seeded', ?)", (str(time.time()),))
            self.con.commit()

    # ----- helpers -----
    def _list(self, person: str, lid: str) -> sqlite3.Row:
        row = self.con.execute("SELECT * FROM lists WHERE id=?", (lid,)).fetchone()
        if not row or (row["owner"] and row["owner"] != person):
            raise ShoppingError(404, "list_not_found")
        return row

    def category(self, name: str) -> str:
        row = self.con.execute("SELECT category FROM item_category WHERE key=?", (key(name),)).fetchone()
        return row["category"] if row else guess_category(name)

    def _list_dict(self, row) -> dict:
        route = json.loads(row["route"]) if row["route"] else ROUTES.get(row["template"], ROUTES["supermarket"])
        route = [c for c in route if c in CATEGORIES] + [c for c in CATEGORIES if c not in route]
        return {"id": row["id"], "name": row["name"], "private": row["owner"] is not None, "icon": row["icon"],
                "template": row["template"], "custom_route": row["route"] is not None, "route": route}

    # ----- lists -----
    def lists(self, person: str) -> list[dict]:
        with self.lock:
            rows = self.con.execute(
                "SELECT * FROM lists WHERE owner IS NULL OR owner=? ORDER BY pos", (person,)).fetchall()
            out = []
            for r in rows:
                d = self._list_dict(r)
                d["open"] = self.con.execute("SELECT COUNT(*) FROM items WHERE list=? AND open=1",
                                             (r["id"],)).fetchone()[0]
                out.append(d)
            return out

    def create_list(self, person: str, name: str, private: bool, icon: str | None, template: str) -> dict:
        if template not in ROUTES:
            raise ShoppingError(400, "unknown_template")
        with self.lock:
            pos = (self.con.execute("SELECT MAX(pos) FROM lists").fetchone()[0] or 0) + 1
            lid = secrets.token_hex(6)
            self.con.execute("INSERT INTO lists(id,name,owner,icon,template,pos) VALUES (?,?,?,?,?,?)",
                             (lid, name.strip(), person if private else None, icon, template, pos))
            self.con.commit()
            return self._list_dict(self.con.execute("SELECT * FROM lists WHERE id=?", (lid,)).fetchone())

    def update_list(self, person: str, lid: str, name: str, private: bool, icon: str | None, template: str) -> None:
        if template not in ROUTES:
            raise ShoppingError(400, "unknown_template")
        with self.lock:
            self._list(person, lid)
            self.con.execute("UPDATE lists SET name=?, owner=?, icon=?, template=? WHERE id=?",
                             (name.strip(), person if private else None, icon, template, lid))
            self.con.commit()

    def set_route(self, person: str, lid: str, route: list[str] | None) -> None:
        if route is not None and (set(route) - set(CATEGORIES)):
            raise ShoppingError(400, "unknown_category")
        with self.lock:
            self._list(person, lid)
            self.con.execute("UPDATE lists SET route=? WHERE id=?", (json.dumps(route) if route else None, lid))
            self.con.commit()

    def delete_list(self, person: str, lid: str) -> None:
        with self.lock:
            self._list(person, lid)
            self.con.execute("DELETE FROM items WHERE list=?", (lid,))
            self.con.execute("DELETE FROM lists WHERE id=?", (lid,))
            self.con.commit()

    # ----- items -----
    def items(self, person: str, lid: str) -> dict:
        with self.lock:
            lst = self._list_dict(self._list(person, lid))
            rows = self.con.execute("SELECT * FROM items WHERE list=?", (lid,)).fetchall()
            order = {c: i for i, c in enumerate(lst["route"])}
            items = [{"id": r["id"], "name": r["name"], "note": r["note"], "open": bool(r["open"]),
                      "category": self.category(r["name"]), "pos": r["pos"], "bought": r["bought"]} for r in rows]
            open_ = sorted((i for i in items if i["open"]), key=lambda i: (order.get(i["category"], 99), i["pos"]))
            done = sorted((i for i in items if not i["open"]), key=lambda i: -(i["bought"] or 0))
            return {"list": lst, "open": open_, "recent": done[:60]}

    def add(self, person: str, lid: str, name: str, note: str = "") -> tuple[dict, bool]:
        """Returns (item, created). Re-opens an existing row with the same name."""
        name = re.sub(r"\s+", " ", name).strip()
        if not name:
            raise ShoppingError(400, "empty_name")
        with self.lock:
            self._list(person, lid)
            k = key(name)
            row = self.con.execute("SELECT * FROM items WHERE list=? AND key=?", (lid, k)).fetchone()
            pos = time.time()
            if row:
                was_open = bool(row["open"])
                self.con.execute("UPDATE items SET open=1, note=?, pos=? WHERE id=?",
                                 (note or row["note"], row["pos"] if was_open else pos, row["id"]))
                iid, created = row["id"], not was_open
            else:
                iid, created = secrets.token_hex(6), True
                self.con.execute("INSERT INTO items(id,list,key,name,note,open,pos) VALUES (?,?,?,?,?,1,?)",
                                 (iid, lid, k, name, note, pos))
            self.con.commit()
            return {"id": iid, "name": name, "category": self.category(name)}, created

    def _item(self, person: str, lid: str, iid: str) -> sqlite3.Row:
        self._list(person, lid)
        row = self.con.execute("SELECT * FROM items WHERE id=? AND list=?", (iid, lid)).fetchone()
        if not row:
            raise ShoppingError(404, "item_not_found")
        return row

    def set_open(self, person: str, lid: str, iid: str, open_: bool) -> None:
        with self.lock:
            self._item(person, lid, iid)
            if open_:
                self.con.execute("UPDATE items SET open=1, pos=? WHERE id=?", (time.time(), iid))
            else:
                self.con.execute("UPDATE items SET open=0, bought=? WHERE id=?", (time.time(), iid))
            self.con.commit()

    def set_note(self, person: str, lid: str, iid: str, note: str) -> None:
        with self.lock:
            self._item(person, lid, iid)
            self.con.execute("UPDATE items SET note=? WHERE id=?", (note.strip(), iid))
            self.con.commit()

    def remove(self, person: str, lid: str, iid: str) -> None:
        with self.lock:
            self._item(person, lid, iid)
            self.con.execute("DELETE FROM items WHERE id=?", (iid,))
            self.con.commit()

    def set_category(self, name: str, category: str) -> None:
        if category not in CATEGORIES:
            raise ShoppingError(400, "unknown_category")
        with self.lock:
            self.con.execute("INSERT OR REPLACE INTO item_category VALUES (?,?)", (key(name), category))
            self.con.commit()

    def find_list(self, person: str, name: str | None) -> str:
        ls = self.lists(person)
        if not ls:
            raise ShoppingError(404, "no_lists")
        if name:
            n = key(name)
            for l in ls:
                if key(l["name"]) == n or l["id"] == name:
                    return l["id"]
            for l in ls:
                if n in key(l["name"]):
                    return l["id"]
        return ls[0]["id"]


class ListIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    private: bool = False
    icon: str | None = Field(None, max_length=8)   # an emoji
    template: str = "supermarket"


class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    note: str = Field("", max_length=200)


class ItemPatch(BaseModel):
    open: bool | None = None
    note: str | None = Field(None, max_length=200)


class RouteIn(BaseModel):
    route: list[str] | None


class CategoryIn(BaseModel):
    name: str
    category: str


def setup(ctx: AppContext, settings: dict) -> Module:
    lang = ctx.config.household.language
    defaults = settings.get("default_lists") or (["Supermarkt", "Drogerie"] if lang == "de" else ["Supermarket", "Drugstore"])
    store = Store(ctx.data_dir / "shopping.db", defaults)

    router = APIRouter(prefix="/api/shopping", tags=["shopping"])
    allowed = require_module("shopping")

    def run(fn, *a):
        try:
            return fn(*a)
        except ShoppingError as e:
            raise HTTPException(e.status, str(e))

    @router.get("/meta")
    def meta(_: Person = Depends(allowed)):
        return {"categories": list(CATEGORIES), "templates": ROUTES}

    @router.get("/lists")
    def get_lists(p: Person = Depends(allowed)):
        return store.lists(p.id)

    @router.post("/lists")
    def post_list(body: ListIn, p: Person = Depends(allowed)):
        return run(store.create_list, p.id, body.name, body.private, body.icon, body.template)

    @router.put("/lists/{lid}")
    def put_list(lid: str, body: ListIn, p: Person = Depends(allowed)):
        run(store.update_list, p.id, lid, body.name, body.private, body.icon, body.template)
        return {"ok": True}

    @router.put("/lists/{lid}/route")
    def put_route(lid: str, body: RouteIn, p: Person = Depends(allowed)):
        run(store.set_route, p.id, lid, body.route)
        return {"ok": True}

    @router.delete("/lists/{lid}")
    def del_list(lid: str, p: Person = Depends(allowed)):
        run(store.delete_list, p.id, lid)
        return {"ok": True}

    @router.get("/lists/{lid}/items")
    def get_items(lid: str, p: Person = Depends(allowed)):
        return run(store.items, p.id, lid)

    @router.post("/lists/{lid}/items")
    def post_item(lid: str, body: ItemIn, p: Person = Depends(allowed)):
        item, created = run(store.add, p.id, lid, body.name, body.note)
        return {"item": item, "created": created}

    @router.patch("/lists/{lid}/items/{iid}")
    def patch_item(lid: str, iid: str, body: ItemPatch, p: Person = Depends(allowed)):
        if body.open is not None:
            run(store.set_open, p.id, lid, iid, body.open)
        if body.note is not None:
            run(store.set_note, p.id, lid, iid, body.note)
        return {"ok": True}

    @router.delete("/lists/{lid}/items/{iid}")
    def del_item(lid: str, iid: str, p: Person = Depends(allowed)):
        run(store.remove, p.id, lid, iid)
        return {"ok": True}

    @router.put("/category")
    def put_category(body: CategoryIn, _: Person = Depends(allowed)):
        run(store.set_category, body.name, body.category)
        return {"ok": True}

    # ----- AI tools -----
    async def tool_add(call: ToolCall, args: dict):
        lid = store.find_list(call.person.id, args.get("list"))
        added = []
        for name in args.get("items") or []:
            item, created = store.add(call.person.id, lid, str(name))
            added.append({"name": item["name"], "new": created})
        return {"list": next(l["name"] for l in store.lists(call.person.id) if l["id"] == lid), "added": added}

    async def tool_show(call: ToolCall, args: dict):
        out = {}
        for l in store.lists(call.person.id):
            if args.get("list") and store.find_list(call.person.id, args["list"]) != l["id"]:
                continue
            out[l["name"]] = [i["name"] + (f" ({i['note']})" if i["note"] else "")
                              for i in store.items(call.person.id, l["id"])["open"]]
        return out

    tools = [
        Tool("add_to_shopping_list",
             "Put one or more items on a shopping list. list = list name (optional, default: first list).",
             {"type": "object", "required": ["items"], "properties": {
                 "list": {"type": "string"}, "items": {"type": "array", "items": {"type": "string"}}}}, tool_add),
        Tool("show_shopping_lists", "Show open items of all shopping lists (or one list).",
             {"type": "object", "properties": {"list": {"type": "string"}}}, tool_show),
    ]

    async def briefing(person: Person, lang: str) -> str | None:
        ls = [l for l in store.lists(person.id) if l["open"]]
        if not ls:
            return None
        head = "Einkauf offen:" if lang == "de" else "Shopping open:"
        return head + " " + ", ".join(f"{l['name']} {l['open']}" for l in ls)

    return Module(id="shopping", router=router, tools=tools, briefing=briefing)
