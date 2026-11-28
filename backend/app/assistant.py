"""TasteBot: a food assistant grounded in TasteMatch's own data.

Two engines share one `Toolbox` (recommend, look up nutrition, log by weight, add a custom food,
rate, undo):

* Claude (when ANTHROPIC_API_KEY is set): tool-use loop, so it understands free-form language
  but every number it states comes from a tool.
* Offline engine (no key or API failure): an intent parser built on the same toolbox and the
  food vocabulary in the database. Less flexible, but it genuinely logs, looks up and recommends.
"""
import json
import os
import re

from . import reference as ref
from . import service
from .service import ServiceError

MODEL = os.environ.get("TASTEMATCH_MODEL", "claude-sonnet-5-5")
MAX_TURNS = 8
MAX_HISTORY = 20

SYSTEM = """You are TasteBot, the food assistant inside TasteMatch, a meal recommendation and calorie tracking app.

Rules
- Use your tools for every food fact. Never state calories or macros from memory; call lookup_nutrition.
- To recommend meals call get_recommendations (it already respects the user's diet and taste profile).
  Use max_calories when they give a limit or ask what fits their remaining calories (call get_today first).
- When the user says they ate/drank something, call log_food once per item with the weight if they gave one
  (grams) or a count (servings). Do not log hypothetical or planned meals.
- If a food is unknown to lookup_nutrition and the user gave (or you can reasonably estimate) its nutrition,
  call add_custom_food and say clearly that the values are estimates if you estimated them. If you cannot
  estimate sensibly, ask the user for calories per serving.
- "I love/hate X" means call rate_food. "Undo/remove that" means undo_last_log.
- Reply in 1-4 short sentences. Mention the totals returned by tools; do not repeat long lists the UI already shows.
- You are not a doctor. For medical conditions, eating disorders or extreme diets, suggest a professional and
  do not give numeric diet targets."""

TOOLS = [
    {"name": "get_recommendations",
     "description": "Personalised meal suggestions ranked by the user's taste profile, always within their diet. The UI shows them as cards.",
     "input_schema": {"type": "object", "properties": {
         "max_calories": {"type": "integer", "description": "Per-meal calorie cap"},
         "limit": {"type": "integer", "minimum": 1, "maximum": 6},
         "tag": {"type": "string", "description": "Optional keyword such as spicy, soup, breakfast, light, italian"},
         "sort_by": {"type": "string", "enum": ["match", "protein", "calories_low", "carbs_low"]}}}},
    {"name": "get_today",
     "description": "Calories and macros eaten today vs the daily goal, plus the list of diary entries.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "lookup_nutrition",
     "description": "Nutrition for a food (catalogue dish, the user's own food, or a built-in ingredient reference), optionally for a weight in grams.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "grams": {"type": "number"}}, "required": ["name"]}},
    {"name": "log_food",
     "description": "Add a food the user ate to today's diary. Give grams if they stated a weight, else servings (count).",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "grams": {"type": "number"},
                                                       "servings": {"type": "number"}}, "required": ["name"]}},
    {"name": "add_custom_food",
     "description": "Save a new food to the user's own list. Nutrition is for ONE serving of serving_g grams, or per 100 g if per100g is true.",
     "input_schema": {"type": "object", "properties": {
         "name": {"type": "string"}, "calories": {"type": "number"}, "protein": {"type": "number"},
         "carbs": {"type": "number"}, "fat": {"type": "number"}, "serving_g": {"type": "number"},
         "diet": {"type": "string", "enum": ["vegan", "vegetarian", "non-veg"]}, "per100g": {"type": "boolean"}},
         "required": ["name", "calories"]}},
    {"name": "rate_food",
     "description": "Record the user's opinion of a dish (1 = hate, 5 = love). This trains their recommendations.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "rating": {"type": "integer", "minimum": 1, "maximum": 5}},
                      "required": ["name", "rating"]}},
    {"name": "undo_last_log",
     "description": "Remove the most recent diary entry from today.",
     "input_schema": {"type": "object", "properties": {}}},
]


def llm_enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


class Toolbox:
    """The only way the bot touches data. Each method returns JSON-serialisable results."""

    def __init__(self, conn, user):
        self.conn, self.user = conn, user
        self.actions: list[str] = []
        self.recs: list[dict] = []

    def call(self, name: str, args: dict):
        fn = getattr(self, "t_" + name, None)
        if fn is None:
            return {"error": f"Unknown tool {name}"}
        try:
            return fn(**(args or {}))
        except ServiceError as e:
            return {"error": e.message}
        except (TypeError, ValueError, KeyError) as e:
            return {"error": f"Bad arguments: {e}"}

    # -- read --
    def t_get_recommendations(self, max_calories=None, limit=3, tag=None, sort_by="match"):
        limit = max(1, min(int(limit or 3), 6))
        pool = service.recommend_for(self.conn, self.user, max_calories or None, 40)
        matched_tag = True
        if tag:
            t = tag.strip().lower().replace(" ", "-")
            hit = [r for r in pool if t in r["tags"].split(",") or t == r["cuisine"] or t in r["name"].lower()]
            matched_tag, pool = bool(hit), (hit or pool)
        head = pool[:25] if sort_by != "match" else pool[:15]
        if sort_by == "protein":
            head.sort(key=lambda r: -r["protein"])
        elif sort_by == "calories_low":
            head.sort(key=lambda r: r["calories"])
        elif sort_by == "carbs_low":
            head.sort(key=lambda r: r["carbs"])
        out = head[:limit]
        self.recs = out
        res = {"recommendations": [{k: r[k] for k in ("id", "name", "calories", "protein", "carbs", "fat", "reason")} for r in out]}
        if tag and not matched_tag:
            res["note"] = f"Nothing matched '{tag}', so these are the best overall matches."
        if not out:
            res["note"] = "No foods fit those limits."
        return res

    def t_get_today(self):
        return {**service.today_totals(self.conn, self.user),
                "entries": [{"id": e["id"], "name": e["name"], "grams": e["grams"], "calories": e["calories"]}
                            for e in service.diary_today(self.conn, self.user["id"])]}

    def t_lookup_nutrition(self, name, grams=None):
        r = service.resolve(self.conn, self.user["id"], name, grams, "g" if grams else None)
        if not r:
            sug = [s["name"] for s in service.search(self.conn, self.user["id"], name, 3)]
            return {"found": False, "suggestions": sug}
        return {"found": True, "name": r["name"], "grams": r["grams"], "servings": r["servings"], **r["nutrition"],
                "source": r["source"], **({"note": r["note"]} if r["note"] else {})}

    # -- write --
    def t_log_food(self, name, grams=None, servings=None):
        r = service.resolve(self.conn, self.user["id"], name, grams or servings, "g" if grams else None)
        if not r:
            return {"error": f"'{name}' is not in the catalogue or reference. Ask for its calories and use add_custom_food."}
        if r["source"] == "reference":
            e = service.log_entry(self.conn, self.user["id"], ref_name=r["ref"], grams=r["grams"])
        elif r["grams"]:
            e = service.log_entry(self.conn, self.user["id"], food_id=r["food_id"], grams=r["grams"])
        else:
            e = service.log_entry(self.conn, self.user["id"], food_id=r["food_id"], servings=r["servings"])
        self.actions.append("logged")
        t = service.today_totals(self.conn, self.user)
        return {"logged": e, "today_calories": round(t["calories"]), "goal": t["goal"], **({"note": r["note"]} if r["note"] else {})}

    def t_add_custom_food(self, name, calories, protein=0, carbs=0, fat=0, serving_g=None, diet=None, per100g=False):
        diet = diet or (self.user["diet"] if self.user["diet"] != "any" else "vegetarian")
        f = service.create_food(self.conn, self.user["id"], name=name, diet=diet, calories=float(calories),
                                protein=float(protein or 0), carbs=float(carbs or 0), fat=float(fat or 0),
                                serving_g=float(serving_g) if serving_g else None, per100=bool(per100g))
        self.actions.append("food_added")
        return {"added": {k: f[k] for k in ("id", "name", "diet", "calories", "protein", "carbs", "fat", "serving_g")}}

    def t_rate_food(self, name, rating):
        best, best_s = None, 0.0
        for f in service.list_foods(self.conn, self.user["id"]):
            if f["ingredient"]:
                continue
            s = ref.score(name, f["name"])
            if s > best_s:
                best, best_s = f, s
        if not best or best_s < 0.72:
            return {"error": f"I can only rate dishes from the catalogue or your own foods, and couldn't find '{name}'."}
        service.rate(self.conn, self.user["id"], best["id"], int(rating))
        self.actions.append("rated")
        return {"rated": best["name"], "rating": int(rating)}

    def t_undo_last_log(self):
        entries = service.diary_today(self.conn, self.user["id"])
        if not entries:
            return {"error": "Nothing logged today."}
        service.delete_entry(self.conn, self.user["id"], entries[0]["id"])
        self.actions.append("logged")
        return {"removed": entries[0]["name"], "calories": entries[0]["calories"]}


# ---------------- Claude engine ----------------

def _clean(messages):
    msgs = [{"role": m["role"], "content": m["content"]} for m in messages[-MAX_HISTORY:]]
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    return msgs


def _chat_llm(tb: Toolbox, messages, client=None) -> str:
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    u = tb.user
    system = SYSTEM + f"\n\nUser: {u['name']}, diet={u['diet']}, daily goal={u['calorie_goal']} kcal."
    convo = _clean(messages)
    for _ in range(MAX_TURNS):
        resp = client.messages.create(model=MODEL, max_tokens=700, system=system, tools=TOOLS, messages=convo)
        if resp.stop_reason != "tool_use":
            text = "".join(b.text for b in resp.content if b.type == "text").strip()
            return text or "Done."
        convo.append({"role": "assistant", "content": resp.content})
        results = [{"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(tb.call(b.name, b.input))}
                   for b in resp.content if b.type == "tool_use"]
        convo.append({"role": "user", "content": results})
    return "Sorry, I got tangled up on that one. Could you rephrase it?"


# ---------------- offline engine ----------------

_GREET = re.compile(r"^\s*(hi|hello|hey|yo|good (morning|afternoon|evening)|help|what can you do|\?)\W*$", re.I)
_UNDO = re.compile(r"\b(undo|remove|delete)\b.*\b(last|that|it|previous)\b|^\s*undo\b", re.I)
_ADDFOOD = re.compile(r"^\s*(?:please\s+)?(?:add|create|save|new)\s+(?:a\s+|my\s+)?(?:new\s+|custom\s+|own\s+)?food\b[:\s-]*(.*)$", re.I)
_RATE = re.compile(r"\b(?:i\s+)?(love|really like|like|enjoy|hate|dislike|can'?t stand|don'?t like|do not like)\s+(.+)$", re.I)
_LOG = re.compile(r"^\s*(?:i\s+(?:just\s+)?(?:ate|had|drank|eaten|finished)|log|ate|had|drank|add(?!\s+(?:a\s+|my\s+)?(?:new\s+|custom\s+|own\s+)?food))\b\s*(.*)$", re.I)
_NUTRI = re.compile(r"\b(calories|kcal|protein|carbs?|fat|nutrition|macros?|how (?:healthy|many))\b.*?\b(?:in|of|for|does|has|have)\b\s*(.+)$", re.I)
_TODAY = re.compile(r"\b(left|remaining|so far|how am i doing|summary|today'?s? (?:total|intake|calories)|eaten today|what (?:have )?i (?:eaten|had|ate))\b", re.I)

_SYN = {"veggie": "vegetable", "veg": "vegetable", "vegetables": "vegetable", "fiber": "fibre", "streetfood": "street-food",
        "street": "street-food", "yoghurt": "yogurt", "noodle": "noodles", "curries": "curry", "spicy": "spicy",
        "sour": "sour", "sweet": "sweet", "creamy": "creamy", "fresh": "fresh", "quick": "light"}
_SKIP_TAGS = {"protein"}  # handled as a sort, not a filter


def _vocab(conn, user_id):
    words = set()
    for f in service.list_foods(conn, user_id):
        if f["ingredient"]:
            continue
        words.update(t for t in f["tags"].split(",") if t)
        words.add(f["cuisine"])
    return words - _SKIP_TAGS - {"custom"}


def _numbers(text: str):
    """Pull calories/macros/weight out of 'add food X 250 kcal 12g protein 30g carbs 8g fat 150g'."""
    n = {}
    t = text.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:kcal|cal|calories)\b|(?:kcal|calories?)\s*[:=]?\s*(\d+(?:\.\d+)?)", t)
    if m:
        n["calories"] = float(m.group(1) or m.group(2))
    for key, pat in (("protein", r"protein"), ("carbs", r"carbs?|carbohydrates?"), ("fat", r"fats?")):
        m = re.search(rf"(\d+(?:\.\d+)?)\s*g?\s*(?:of\s+)?(?:{pat})\b|\b(?:{pat})\s*[:=]?\s*(\d+(?:\.\d+)?)", t)
        if m:
            n[key] = float(m.group(1) or m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:g|gm|grams?)\b(?!\s*(?:of\s+)?(?:protein|carbs?|carbohydrates?|fats?))", t)
    if m:
        n["serving_g"] = float(m.group(1))
    n["per100g"] = bool(re.search(r"per\s*100\s*g|/\s*100\s*g|100\s*g\s+serving", t)) or None
    for d, pat in (("non-veg", r"non[- ]?veg|meat|chicken|fish|beef"), ("vegan", r"\bvegan\b"), ("vegetarian", r"vegetarian")):
        if re.search(pat, t):
            n["diet"] = d
            break
    return n


def _fmt_nutri(name, r):
    amt = f"{r['grams']:g} g " if r.get("grams") else (f"{r['servings']:g} serving(s) of " if r.get("servings") else "")
    return f"{amt}{name}: {round(r['calories'])} kcal, {r['protein']:g} g protein, {r['carbs']:g} g carbs, {r['fat']:g} g fat"


def _chat_rules(tb: Toolbox, messages) -> str:
    text = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "").strip()
    low = text.lower()
    u = tb.user

    if _GREET.match(low):
        return ("Hi! I can suggest meals, log what you eat by weight (try \"I ate 200g rice and 2 eggs\"), "
                "tell you the calories in a food, save your own foods (\"add food Mum's curry 350 kcal 20g protein 150g\"), "
                "and learn your taste (\"I love paneer tikka\").")

    if _UNDO.search(low):
        r = tb.call("undo_last_log", {})
        return r["error"] if "error" in r else f"Removed {r['removed']} ({round(r['calories'])} kcal) from today."

    m = _ADDFOOD.match(text)
    if m:
        body = m.group(1)
        nums = _numbers(body)
        name = re.split(r"\s*(?:[:,;]|\bis\b|\bwith\b|\bhas\b|\b\d)", body, maxsplit=1)[0].strip(" -'\"")
        if not name:
            return "What's the food called? Try: add food Chicken Rice 520 kcal 30g protein 60g carbs 14g fat 350g"
        if "calories" not in nums:
            item, _ = ref.match(name)
            if item and nums.get("serving_g"):
                k = nums["serving_g"] / 100
                nums.update({x: round(item[x] * k, 1) for x in ("calories", "protein", "carbs", "fat")})
            else:
                return (f"I need the calories for {name}. Example: add food {name} 350 kcal 20g protein 40g carbs 10g fat 250g "
                        "(the last number is the serving weight).")
        args = {"name": name, **{k: v for k, v in nums.items() if v is not None}}
        r = tb.call("add_custom_food", args)
        if "error" in r:
            return r["error"]
        a = r["added"]
        w = f" per {a['serving_g']:g} g" if a["serving_g"] else " per serving"
        return (f"Saved {a['name']}: {a['calories']} kcal{w}, {a['protein']:g} g protein. "
                f"I marked it {a['diet']}; you can now log it by weight or ask me to recommend it.")

    wants_food = re.search(r"\b(eat|recommend|suggest|hungry|dinner|lunch|breakfast|snack|meal|fit|should|options?)\b", low)
    if _TODAY.search(low) and not _LOG.match(text) and not wants_food:
        r = tb.call("get_today", {})
        left = round(r["remaining"])
        s = f"You've had {round(r['calories'])} of {r['goal']} kcal today ({round(r['protein'])} g protein, {round(r['carbs'])} g carbs, {round(r['fat'])} g fat). "
        return s + (f"About {left} kcal left." if left >= 0 else f"That's {-left} kcal over your goal.")

    m = _LOG.match(text)
    if m and m.group(1).strip():
        items = ref.parse_items(m.group(1))
        if items:
            done, missed = [], []
            for it in items:
                grams = it["qty"] if it["unit"] in ("g", "gm", "gram", "grams") else None
                if it["unit"] in ref.UNIT_G and it["unit"] not in ("g", "gm", "gram", "grams"):
                    grams = (it["qty"] or 1) * ref.UNIT_G[it["unit"]]
                r = tb.call("log_food", {"name": it["name"], "grams": grams,
                                         "servings": None if grams else (it["qty"] or 1)})
                if "error" in r:
                    missed.append(it["name"])
                else:
                    e = r["logged"]
                    w = f"{e['grams']:g} g " if e["grams"] else (f"{e['servings']:g} x " if e["servings"] != 1 else "")
                    done.append(f"{w}{e['name']} ({e['calories']} kcal)")
                    total = (r["today_calories"], r["goal"])
            out = ""
            if done:
                out = f"Logged {', '.join(done)}. Today: {total[0]} of {total[1]} kcal."
            if missed:
                out += (" " if out else "") + (f"I don't know {', '.join(missed)} yet. Tell me its calories and I'll save it, "
                                               f"e.g. \"add food {missed[0]} 300 kcal 12g protein 100g\".")
            return out

    m = _RATE.search(low)
    if m and not re.search(r"\b(what|how|which)\b", low):
        word = m.group(1)
        score = 5 if word in ("love", "really like") else 4 if word in ("like", "enjoy") else 1
        target = re.sub(r"\b(a lot|so much|very much|food|dish)\b|[.!?]", "", m.group(2)).strip()
        r = tb.call("rate_food", {"name": target, "rating": score})
        if "error" not in r:
            verb = "liked" if score >= 4 else "disliked"
            return f"Noted, I'll remember you {verb} {r['rated']} and tune your picks."
        # fall through: maybe it was a recommendation request like "I like spicy food"

    m = _NUTRI.search(low)
    if m or (not re.search(r"\b(eat|recommend|suggest|hungry|dinner|lunch|breakfast|snack|meal)\b", low) and ref.parse_items(text)
             and len(text.split()) <= 6):
        subject = m.group(2) if m else text
        items = ref.parse_items(subject)
        lines = []
        for it in items:
            grams = it["qty"] if it["unit"] in ("g", "gm", "gram", "grams") else None
            r = tb.call("lookup_nutrition", {"name": it["name"], "grams": grams})
            if r.get("found"):
                lines.append(_fmt_nutri(r["name"], r))
        if lines:
            return "; ".join(lines) + ". (Estimates; real products vary.)"

    # --- recommendations ---
    args: dict = {"limit": 3}
    cap = re.search(r"(?:under|below|less than|max(?:imum)?|up to|within|around)\s*(\d{2,4})", low)
    if cap:
        args["max_calories"] = int(cap.group(1))
    elif re.search(r"\b(fit|budget|left|remaining)\b", low):
        args["max_calories"] = max(150, round(tb.call("get_today", {})["remaining"]))
    if re.search(r"high[- ]protein|protein[- ]rich|more protein|lots of protein|build muscle|gym", low):
        args["sort_by"] = "protein"
    elif re.search(r"low[- ]cal|light|diet|lose weight|fewer calories", low):
        args["sort_by"] = "calories_low"
    elif re.search(r"low[- ]carb|keto", low):
        args["sort_by"] = "carbs_low"
    vocab = _vocab(tb.conn, u["id"])
    words = {_SYN.get(w, w) for w in re.findall(r"[a-z-]+", low)} | set(re.findall(r"street food", low) and ["street-food"])
    hits = [w for w in words if w in vocab]
    if "breakfast" in low:
        hits = ["breakfast"]
    if hits:
        args["tag"] = hits[0]
    r = tb.call("get_recommendations", args)
    recs = r.get("recommendations", [])
    if not recs:
        return r.get("note", "Nothing fits that. Try raising the calorie limit.")
    lines = "; ".join(f"{x['name']} ({x['calories']} kcal, {x['protein']:g} g protein)" for x in recs)
    intro = r.get("note") or "Here are my top picks for you."
    return f"{intro} {lines}. {recs[0]['reason']}."


def chat(conn, user, messages, client=None) -> dict:
    """Return {reply, actions, recs, mode, note?}. `client` lets tests inject a fake Anthropic client."""
    tb = Toolbox(conn, user)
    mode, note = "offline", None
    reply = None
    if client is not None or llm_enabled():
        try:
            reply, mode = _chat_llm(tb, messages, client), "ai"
        except Exception as e:  # keep the chat usable if the API is down or the key is wrong
            if client is not None:
                raise
            note = f"AI is unavailable right now ({type(e).__name__}), so I'm using offline mode."
    if reply is None:
        reply = _chat_rules(tb, messages)
    return {"reply": reply, "actions": sorted(set(tb.actions)), "recs": tb.recs, "mode": mode, **({"note": note} if note else {})}
