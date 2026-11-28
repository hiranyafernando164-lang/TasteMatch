"""Built-in reference of common foods, nutrition per 100 g (cooked/ready-to-eat unless stated).

Values are rounded averages from public food-composition data (USDA-style). They are
estimates: real products vary. `piece_g` is the typical weight of one item/slice/piece and
`default_g` the weight assumed when the user gives no amount.
"""
import difflib
import re

# aliases (first is the display name), kcal, protein, carbs, fat, piece_g, default_g, diet
_RAW = [
 (["white rice", "rice", "steamed rice", "cooked rice"], 130, 2.7, 28, 0.3, None, 200, "vegan"),
 (["brown rice"], 123, 2.7, 26, 1.0, None, 200, "vegan"),
 (["roti", "chapati", "paratha"], 297, 9, 46, 7, 40, 40, "vegan"),
 (["bread", "white bread", "toast"], 265, 9, 49, 3.2, 30, 30, "vegan"),
 (["whole wheat bread", "brown bread"], 247, 13, 41, 3.4, 30, 30, "vegan"),
 (["pasta", "spaghetti"], 158, 5.8, 31, 0.9, None, 200, "vegan"),
 (["noodles"], 138, 4.5, 25, 2.1, None, 200, "vegan"),
 (["oats", "rolled oats"], 389, 17, 66, 7, None, 40, "vegan"),
 (["oatmeal", "porridge"], 71, 2.5, 12, 1.5, None, 250, "vegan"),
 (["cornflakes", "cereal"], 357, 7, 84, 0.4, None, 40, "vegan"),
 (["quinoa"], 120, 4.4, 21, 1.9, None, 150, "vegan"),
 (["potato", "boiled potato"], 87, 1.9, 20, 0.1, 150, 150, "vegan"),
 (["sweet potato"], 86, 1.6, 20, 0.1, 130, 130, "vegan"),
 (["french fries", "fries", "chips"], 312, 3.4, 41, 15, None, 100, "vegan"),
 (["egg", "boiled egg", "fried egg"], 143, 12.6, 0.7, 9.5, 50, 50, "vegetarian"),
 (["egg white"], 52, 11, 0.7, 0.2, 33, 33, "vegetarian"),
 (["chicken breast", "chicken", "grilled chicken"], 165, 31, 0, 3.6, None, 120, "non-veg"),
 (["chicken thigh"], 209, 26, 0, 11, None, 120, "non-veg"),
 (["fried chicken"], 246, 19, 9, 15, None, 120, "non-veg"),
 (["beef", "steak"], 250, 26, 0, 15, None, 120, "non-veg"),
 (["pork"], 242, 27, 0, 14, None, 120, "non-veg"),
 (["mutton", "lamb"], 258, 25, 0, 17, None, 120, "non-veg"),
 (["salmon"], 206, 22, 0, 12, None, 120, "non-veg"),
 (["fish", "white fish"], 128, 26, 0, 2.7, None, 120, "non-veg"),
 (["tuna", "canned tuna"], 116, 26, 0, 1, None, 100, "non-veg"),
 (["prawns", "shrimp"], 99, 24, 0.2, 0.3, None, 100, "non-veg"),
 (["sausage"], 301, 12, 2, 27, 50, 50, "non-veg"),
 (["bacon"], 541, 37, 1.4, 42, 8, 24, "non-veg"),
 (["tofu"], 76, 8, 1.9, 4.8, None, 100, "vegan"),
 (["paneer"], 296, 18, 3.6, 23, None, 80, "vegetarian"),
 (["lentils", "dal", "dhal", "parippu"], 116, 9, 20, 0.4, None, 150, "vegan"),
 (["chickpeas"], 164, 8.9, 27, 2.6, None, 120, "vegan"),
 (["kidney beans", "beans"], 127, 8.7, 23, 0.5, None, 120, "vegan"),
 (["milk", "whole milk"], 61, 3.2, 4.8, 3.3, None, 250, "vegetarian"),
 (["skim milk"], 34, 3.4, 5, 0.1, None, 250, "vegetarian"),
 (["yogurt", "curd", "plain yogurt"], 61, 3.5, 4.7, 3.3, None, 150, "vegetarian"),
 (["greek yogurt"], 97, 9, 3.9, 5, None, 150, "vegetarian"),
 (["cheese", "cheddar"], 403, 25, 1.3, 33, 20, 30, "vegetarian"),
 (["butter"], 717, 0.9, 0.1, 81, 5, 10, "vegetarian"),
 (["olive oil", "oil", "vegetable oil"], 884, 0, 0, 100, None, 14, "vegan"),
 (["coconut milk"], 197, 2, 2.8, 21, None, 100, "vegan"),
 (["grated coconut", "coconut"], 354, 3.3, 15, 33, None, 30, "vegan"),
 (["banana"], 89, 1.1, 23, 0.3, 118, 118, "vegan"),
 (["apple"], 52, 0.3, 14, 0.2, 182, 182, "vegan"),
 (["orange"], 47, 0.9, 12, 0.1, 131, 131, "vegan"),
 (["mango"], 60, 0.8, 15, 0.4, 200, 150, "vegan"),
 (["pineapple"], 50, 0.5, 13, 0.1, None, 150, "vegan"),
 (["papaya"], 43, 0.5, 11, 0.3, None, 150, "vegan"),
 (["watermelon"], 30, 0.6, 7.6, 0.2, None, 200, "vegan"),
 (["grapes"], 69, 0.7, 18, 0.2, None, 100, "vegan"),
 (["strawberries"], 32, 0.7, 7.7, 0.3, None, 100, "vegan"),
 (["avocado"], 160, 2, 9, 15, 150, 100, "vegan"),
 (["pizza"], 266, 11, 33, 10, 107, 107, "vegetarian"),
 (["burger", "beef burger"], 295, 17, 24, 14, 200, 200, "non-veg"),
 (["dark chocolate"], 546, 5, 61, 31, None, 20, "vegan"),
 (["chocolate", "milk chocolate"], 535, 7.7, 59, 30, None, 20, "vegetarian"),
 (["biscuit", "biscuits", "cookie", "cookies"], 450, 6, 70, 16, 10, 20, "vegetarian"),
 (["cake"], 350, 5, 50, 15, None, 80, "vegetarian"),
 (["ice cream"], 207, 3.5, 24, 11, None, 70, "vegetarian"),
 (["sugar"], 387, 0, 100, 0, 4, 4, "vegan"),
 (["honey"], 304, 0.3, 82, 0, 21, 21, "vegetarian"),
 (["peanut butter"], 588, 25, 20, 50, 16, 16, "vegan"),
 (["peanuts"], 567, 26, 16, 49, None, 30, "vegan"),
 (["almonds"], 579, 21, 22, 50, None, 30, "vegan"),
 (["cashews", "cashew nuts"], 553, 18, 30, 44, None, 30, "vegan"),
 (["broccoli"], 34, 2.8, 7, 0.4, None, 100, "vegan"),
 (["carrot"], 41, 0.9, 10, 0.2, 60, 60, "vegan"),
 (["tomato"], 18, 0.9, 3.9, 0.2, 120, 120, "vegan"),
 (["cucumber"], 15, 0.7, 3.6, 0.1, None, 100, "vegan"),
 (["onion"], 40, 1.1, 9.3, 0.1, 110, 50, "vegan"),
 (["spinach"], 23, 2.9, 3.6, 0.4, None, 80, "vegan"),
 (["cabbage"], 25, 1.3, 5.8, 0.1, None, 100, "vegan"),
 (["cauliflower"], 25, 1.9, 5, 0.3, None, 100, "vegan"),
 (["mushrooms", "mushroom"], 22, 3.1, 3.3, 0.3, None, 80, "vegan"),
 (["green beans"], 31, 1.8, 7, 0.2, None, 100, "vegan"),
 (["pumpkin"], 26, 1, 6.5, 0.1, None, 100, "vegan"),
 (["brinjal", "eggplant", "aubergine"], 25, 1, 6, 0.2, None, 100, "vegan"),
 (["okra", "ladies fingers"], 33, 1.9, 7, 0.2, None, 100, "vegan"),
 (["bell pepper", "capsicum"], 31, 1, 6, 0.3, 120, 100, "vegan"),
 (["lettuce"], 15, 1.4, 2.9, 0.2, None, 50, "vegan"),
 (["jackfruit"], 95, 1.7, 23, 0.6, None, 100, "vegan"),
 (["coffee", "black coffee"], 1, 0.1, 0, 0, None, 250, "vegan"),
 (["tea", "black tea"], 1, 0, 0.3, 0, None, 250, "vegan"),
 (["milk tea", "tea with milk and sugar"], 40, 1.2, 6.5, 1.2, None, 200, "vegetarian"),
 (["soda", "cola", "soft drink"], 41, 0, 10.6, 0, None, 330, "vegan"),
 (["orange juice", "juice"], 45, 0.7, 10.4, 0.2, None, 250, "vegan"),
 (["beer"], 43, 0.5, 3.6, 0, None, 330, "vegan"),
 (["wine"], 83, 0.1, 2.6, 0, None, 150, "vegan"),
]

REFERENCE = [
    {"name": a[0].title(), "aliases": a, "calories": k, "protein": p, "carbs": c, "fat": f,
     "piece_g": piece, "default_g": dg, "diet": d}
    for a, k, p, c, f, piece, dg, d in _RAW
]

UNIT_G = {"g": 1, "gm": 1, "gram": 1, "grams": 1, "kg": 1000, "ml": 1, "l": 1000, "oz": 28.35,
          "tbsp": 15, "tsp": 5, "cup": 240, "cups": 240}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip()


def _singular(w: str) -> str:
    if len(w) > 3 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokens(s: str) -> list[str]:
    return [_singular(t) for t in norm(s).split()]


def score(query: str, name: str) -> float:
    """0..1 similarity between a user's words and a food name."""
    q, n = tokens(query), tokens(name)
    if not q or not n:
        return 0.0
    if q == n:
        return 1.0
    if set(q) <= set(n):  # "egg" -> "Boiled Egg"
        return 0.92 - 0.04 * (len(n) - len(q))
    if set(n) <= set(q):  # "boiled egg please" contains "egg"
        return 0.8 - 0.03 * (len(q) - len(n))
    return difflib.SequenceMatcher(None, " ".join(q), " ".join(n)).ratio() * 0.9


def match(query: str, threshold: float = 0.72):
    """Best reference item for a query, or None."""
    best, best_s = None, 0.0
    for item in REFERENCE:
        s = max(score(query, a) for a in item["aliases"])
        if s > best_s:
            best, best_s = item, s
    return (best, best_s) if best_s >= threshold else (None, best_s)


def search(query: str, limit: int = 8):
    q = norm(query)
    if not q:
        return []
    scored = []
    for item in REFERENCE:
        s = max(score(q, a) for a in item["aliases"])
        if q in norm(item["name"]) or any(q in norm(a) for a in item["aliases"]):
            s = max(s, 0.75)
        if s >= 0.5:
            scored.append((s, item))
    scored.sort(key=lambda t: -t[0])
    return [i for _, i in scored[:limit]]


def scale(item: dict, grams: float) -> dict:
    k = grams / 100.0
    return {x: round(item[x] * k, 1) for x in ("calories", "protein", "carbs", "fat")}


_NUM_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
              "half": 0.5, "couple": 2}
_UNIT_RE = r"(kg|gm|grams?|g|ml|l|oz|tbsp|tsp|cups?|pieces?|pcs?|slices?|servings?|bowls?|plates?)"
_ITEM_RE = re.compile(
    rf"^\s*(?:(?P<q>\d+(?:\.\d+)?|{'|'.join(_NUM_WORDS)})\s*(?P<u>{_UNIT_RE})?\b\s*(?:of\s+)?)?(?P<name>.+?)"
    rf"(?:\s+(?P<q2>\d+(?:\.\d+)?)\s*(?P<u2>{_UNIT_RE})\b)?\s*$", re.I)


def parse_items(text: str) -> list[dict]:
    """'200g rice and 2 eggs, banana 120 g' -> [{qty, unit, name}, ...]."""
    text = re.sub(r"^\s*(?:i\s+(?:just\s+)?(?:ate|had|drank|eaten)|log|add|had|ate)\s+", "", text.strip(), flags=re.I)
    text = re.sub(r"\b(for|at|as)\s+(breakfast|lunch|dinner|supper|snack|brunch)\b", "", text, flags=re.I)
    text = re.sub(r"\bplease\b|\btoday\b|\bjust\b|[.!?]+$", "", text, flags=re.I)
    out = []
    for chunk in re.split(r"\s*(?:,|\+|&|\band\b|\bwith\b|\bplus\b)\s*", text):
        chunk = chunk.strip()
        if not chunk:
            continue
        m = _ITEM_RE.match(chunk)
        if not m:
            continue
        q = m.group("q") or m.group("q2")
        u = (m.group("u") or m.group("u2") or "").lower() or None
        if q is not None:
            q = _NUM_WORDS.get(q.lower(), None) if not q[0].isdigit() else float(q)
        name = m.group("name").strip()
        if name:
            out.append({"qty": q, "unit": u, "name": name})
    return out
