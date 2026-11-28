"""Domain logic shared by the REST API and the TasteBot assistant."""
import pandas as pd

from . import reference as ref
from .recommender import recommend

ALLOWED = {"any": ("vegan", "vegetarian", "non-veg"), "vegetarian": ("vegan", "vegetarian"), "vegan": ("vegan",)}
MACROS = ("calories", "protein", "carbs", "fat")


class ServiceError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message, self.status = message, status


# ---------- foods ----------

def food_view(r) -> dict:
    d = dict(r)
    d["custom"] = d.get("owner_id") is not None
    d["ingredient"] = "ingredient" in (d.get("tags") or "")
    return d


def list_foods(conn, user_id: int | None = None) -> list[dict]:
    if user_id is None:
        rows = conn.execute("SELECT * FROM foods WHERE owner_id IS NULL ORDER BY name").fetchall()
    else:
        rows = conn.execute("SELECT * FROM foods WHERE owner_id IS NULL OR owner_id=? ORDER BY name", (user_id,)).fetchall()
    return [food_view(r) for r in rows]


def create_food(conn, user_id: int, *, name: str, diet: str, calories: float, protein: float, carbs: float,
                fat: float, serving_g: float | None, per100: bool = False, tags: str = "") -> dict:
    """Create a user-owned food. Values are stored for one serving of `serving_g` grams."""
    name = " ".join(name.split())
    if not name:
        raise ServiceError("Give the food a name.", 422)
    if per100:
        if not serving_g:
            raise ServiceError("Enter the serving weight in grams to convert per-100 g values.", 422)
        k = serving_g / 100.0
        calories, protein, carbs, fat = calories * k, protein * k, carbs * k, fat * k
    exists = conn.execute("SELECT 1 FROM foods WHERE lower(name)=lower(?) AND (owner_id IS NULL OR owner_id=?)",
                          (name, user_id)).fetchone()
    if exists:
        raise ServiceError(f"'{name}' already exists. Pick a different name or delete the old one.", 409)
    cur = conn.execute(
        """INSERT INTO foods (name,cuisine,diet,calories,protein,carbs,fat,tags,owner_id,serving_g)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (name, "custom", diet, round(calories), round(protein, 1), round(carbs, 1), round(fat, 1),
         tags, user_id, serving_g))
    conn.commit()
    return food_view(conn.execute("SELECT * FROM foods WHERE id=?", (cur.lastrowid,)).fetchone())


def delete_food(conn, user_id: int, food_id: int) -> None:
    row = conn.execute("SELECT owner_id FROM foods WHERE id=?", (food_id,)).fetchone()
    if not row:
        raise ServiceError("Food not found", 404)
    if row["owner_id"] != user_id:
        raise ServiceError("You can only delete foods you created.", 403)
    conn.execute("DELETE FROM meal_log WHERE food_id=?", (food_id,))
    conn.execute("DELETE FROM ratings WHERE food_id=?", (food_id,))
    conn.execute("DELETE FROM foods WHERE id=?", (food_id,))
    conn.commit()


def _ensure_reference_food(conn, user_id: int, item: dict) -> int:
    """Materialise a reference item as a per-100 g food owned by the user (so it can be logged)."""
    row = conn.execute("SELECT id FROM foods WHERE owner_id=? AND lower(name)=lower(?)", (user_id, item["name"])).fetchone()
    if row:
        return row["id"]
    f = create_food(conn, user_id, name=item["name"], diet=item["diet"], calories=item["calories"],
                    protein=item["protein"], carbs=item["carbs"], fat=item["fat"], serving_g=100,
                    tags="ingredient,reference")
    return f["id"]


# ---------- search & matching ----------

def search(conn, user_id: int, query: str, limit: int = 12) -> list[dict]:
    """Search catalogue + own foods + reference. Each result has normalised nutrition for `basis_g`."""
    q = ref.norm(query)
    out = []
    for f in list_foods(conn, user_id):
        if f["ingredient"]:  # auto-created from the reference; the reference entry represents it
            continue
        s = ref.score(q, f["name"])
        if q and (q in ref.norm(f["name"]) or q in ref.norm(f["tags"]) or q in ref.norm(f["cuisine"])):
            s = max(s, 0.75)
        if s >= 0.5 or not q:
            out.append((s + (0.02 if f["custom"] else 0), {
                "source": "custom" if f["custom"] else "dish", "id": f["id"], "name": f["name"],
                "basis_g": f["serving_g"], "piece_g": None, "calories": f["calories"], "protein": f["protein"],
                "carbs": f["carbs"], "fat": f["fat"], "diet": f["diet"], "cuisine": f["cuisine"],
                "ingredient": f["ingredient"]}))
    have = {o["name"].lower() for _, o in out}
    for item in ref.search(q):
        if item["name"].lower() in have:
            continue
        out.append((ref.score(q, item["name"]) - 0.01, {
            "source": "reference", "id": None, "name": item["name"], "basis_g": 100, "piece_g": item["piece_g"],
            "default_g": item["default_g"], "calories": item["calories"], "protein": item["protein"],
            "carbs": item["carbs"], "fat": item["fat"], "diet": item["diet"], "cuisine": "reference",
            "ingredient": True}))
    out.sort(key=lambda t: (-t[0], t[1]["name"]))
    return [o for _, o in out[:limit]]


def resolve(conn, user_id: int, name: str, qty: float | None = None, unit: str | None = None) -> dict | None:
    """Turn 'banana' + 120 + 'g' into a loggable entry with nutrition, or None if unknown."""
    best_db, best_db_s = None, 0.0
    for f in list_foods(conn, user_id):
        if f["ingredient"]:
            continue
        s = ref.score(name, f["name"]) + (0.01 if f["custom"] else 0)
        if s > best_db_s:
            best_db, best_db_s = f, s
    item, item_s = ref.match(name)
    use_db = best_db is not None and best_db_s >= 0.72 and best_db_s + 0.001 >= item_s
    if not use_db and item is None:
        return None
    if use_db:
        f = best_db
        if f["serving_g"]:
            grams = _grams(qty, unit, f["serving_g"], None)
            servings = grams / f["serving_g"]
        else:
            grams, servings = None, (qty if qty and unit in (None, "serving", "servings", "bowl", "bowls", "plate", "plates", "piece", "pieces", "pc", "pcs") else 1.0)
        base = {k: f[k] for k in MACROS}
        return {"source": f["owner_id"] and "custom" or "dish", "food_id": f["id"], "ref": None, "name": f["name"],
                "grams": grams, "servings": round(servings, 3), "nutrition": _times(base, servings),
                "note": ("Catalogue dishes are counted per serving, not by weight." if (not f["serving_g"] and unit in ("g", "gm", "gram", "grams", "kg", "oz")) else "")}
    grams = _grams(qty, unit, item["default_g"], item["piece_g"])
    return {"source": "reference", "food_id": None, "ref": item["name"], "name": item["name"], "grams": grams,
            "servings": round(grams / 100, 3), "nutrition": ref.scale(item, grams), "note": ""}


def _times(base: dict, k: float) -> dict:
    return {x: round(base[x] * k, 1) for x in MACROS}


def _grams(qty, unit, default_g, piece_g) -> float:
    unit = (unit or "").lower()
    if unit in ref.UNIT_G:
        return round((qty or 1) * ref.UNIT_G[unit], 1)
    count = qty if qty else 1
    return round(count * (piece_g or default_g), 1)


# ---------- diary ----------

def log_entry(conn, user_id: int, *, food_id: int | None = None, ref_name: str | None = None,
              grams: float | None = None, servings: float | None = None) -> dict:
    if food_id is None and ref_name:
        item, _ = ref.match(ref_name, 0.9)
        if not item:
            raise ServiceError("Unknown reference food", 404)
        food_id = _ensure_reference_food(conn, user_id, item)
    if food_id is None:
        raise ServiceError("Choose a food to log.", 422)
    f = conn.execute("SELECT * FROM foods WHERE id=? AND (owner_id IS NULL OR owner_id=?)", (food_id, user_id)).fetchone()
    if not f:
        raise ServiceError("Food not found", 404)
    if grams is not None:
        if not f["serving_g"]:
            raise ServiceError(f"{f['name']} has no serving weight, so log it by servings instead.", 422)
        servings = grams / f["serving_g"]
    else:
        servings = servings or 1.0
        grams = round(servings * f["serving_g"], 1) if f["serving_g"] else None
    if servings > 50:
        raise ServiceError("That amount looks too large.", 422)
    cur = conn.execute("INSERT INTO meal_log (user_id,food_id,servings,grams) VALUES (?,?,?,?)",
                       (user_id, food_id, servings, grams))
    conn.commit()
    return {"id": cur.lastrowid, "name": f["name"], "grams": grams, "servings": round(servings, 3),
            "calories": round(f["calories"] * servings), "protein": round(f["protein"] * servings, 1),
            "carbs": round(f["carbs"] * servings, 1), "fat": round(f["fat"] * servings, 1)}


def diary_today(conn, user_id: int) -> list[dict]:
    rows = conn.execute(
        """SELECT l.id, l.food_id, f.name, l.grams, l.servings, l.logged_at,
                  ROUND(f.calories*l.servings) calories, ROUND(f.protein*l.servings,1) protein,
                  ROUND(f.carbs*l.servings,1) carbs, ROUND(f.fat*l.servings,1) fat
           FROM meal_log l JOIN foods f ON f.id=l.food_id
           WHERE l.user_id=? AND date(l.logged_at)=date('now') ORDER BY l.id DESC""", (user_id,)).fetchall()
    return [dict(r) for r in rows]


def delete_entry(conn, user_id: int, entry_id: int) -> None:
    cur = conn.execute("DELETE FROM meal_log WHERE id=? AND user_id=?", (entry_id, user_id))
    conn.commit()
    if cur.rowcount == 0:
        raise ServiceError("Diary entry not found", 404)


def today_totals(conn, user) -> dict:
    t = conn.execute(
        """SELECT COALESCE(SUM(f.calories*l.servings),0) calories, COALESCE(SUM(f.protein*l.servings),0) protein,
                  COALESCE(SUM(f.carbs*l.servings),0) carbs, COALESCE(SUM(f.fat*l.servings),0) fat
           FROM meal_log l JOIN foods f ON f.id=l.food_id
           WHERE l.user_id=? AND date(l.logged_at)=date('now')""", (user["id"],)).fetchone()
    totals = {k: round(t[k], 1) for k in t.keys()}
    return {"goal": user["calorie_goal"], "remaining": round(user["calorie_goal"] - totals["calories"], 1), **totals}


# ---------- recommendations & ratings ----------

def recommend_for(conn, user, max_calories=None, limit=5) -> list[dict]:
    foods = pd.read_sql("SELECT * FROM foods WHERE owner_id IS NULL OR owner_id=?", conn, params=(user["id"],))
    ratings = pd.read_sql("SELECT food_id, rating FROM ratings WHERE user_id=?", conn, params=(user["id"],))
    avg = pd.read_sql("SELECT food_id, AVG(rating) a FROM ratings GROUP BY food_id", conn).set_index("food_id")["a"]
    ingredients = set(foods.loc[foods["tags"].str.contains("ingredient"), "id"])
    return recommend(foods, ratings, user["diet"], max_calories, limit, avg, exclude_ids=ingredients)


def rate(conn, user_id: int, food_id: int, rating: int) -> None:
    if not conn.execute("SELECT 1 FROM foods WHERE id=? AND (owner_id IS NULL OR owner_id=?)", (food_id, user_id)).fetchone():
        raise ServiceError("Food not found", 404)
    conn.execute("INSERT INTO ratings VALUES (?,?,?) ON CONFLICT(user_id,food_id) DO UPDATE SET rating=excluded.rating",
                 (user_id, food_id, rating))
    conn.commit()
