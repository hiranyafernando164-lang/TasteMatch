import os, tempfile
os.environ["TASTEMATCH_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
from fastapi.testclient import TestClient
from app.main import app


def test_end_to_end():
    with TestClient(app) as c:
        uid = c.post("/users", json={"name": "Neth", "diet": "vegetarian", "calorie_goal": 2000}).json()["id"]
        foods = {f["name"]: f for f in c.get("/foods").json()}

        cold = c.get(f"/recommendations/{uid}").json()
        assert cold and all(r["diet"] != "non-veg" for r in cold)

        c.post("/ratings", json={"user_id": uid, "food_id": foods["Chana Masala"]["id"], "rating": 5})
        c.post("/ratings", json={"user_id": uid, "food_id": foods["Margherita Pizza"]["id"], "rating": 1})
        recs = c.get(f"/recommendations/{uid}", params={"limit": 5}).json()
        assert recs and all(r["diet"] != "non-veg" for r in recs)
        assert foods["Chana Masala"]["id"] not in [r["id"] for r in recs]
        assert "Chana Masala" in recs[0]["reason"]

        c.post("/log", json={"user_id": uid, "food_id": foods["Dal Tadka"]["id"], "servings": 2})
        t = c.get(f"/nutrition/{uid}/today").json()
        assert t["calories"] == 580 and t["remaining"] == 1420
        a = c.get(f"/analytics/{uid}").json()
        assert a["cuisine_preferences"][0]["cuisine"] == "indian"
        assert c.patch(f"/users/{uid}/goal", json={"calorie_goal": 1700}).json()["calorie_goal"] == 1700
        assert c.get(f"/nutrition/{uid}/today").json()["goal"] == 1700
        assert c.patch(f"/users/{uid}/goal", json={"calorie_goal": 100}).status_code == 422
        assert c.get("/recommendations/999").status_code == 404
        assert c.post("/ratings", json={"user_id": uid, "food_id": 1, "rating": 9}).status_code == 422



def _new_user(c, diet="any", name="T"):
    return c.post("/users", json={"name": name, "diet": diet, "calorie_goal": 2000}).json()["id"]


def test_custom_foods_weights_and_diary():
    with TestClient(app) as c:
        uid, other = _new_user(c, "vegan"), _new_user(c, "any", "Other")
        # per-100g input is converted to the serving weight
        f = c.post("/foods", json={"user_id": uid, "name": "Mum's Curry", "diet": "vegan", "serving_g": 250,
                                   "calories": 140, "protein": 6, "carbs": 18, "fat": 4, "per100": True})
        assert f.status_code == 201 and f.json()["calories"] == 350 and f.json()["protein"] == 15
        fid = f.json()["id"]
        assert c.post("/foods", json={"user_id": uid, "name": "mum's curry", "calories": 1}).status_code == 409
        # visible to the owner only
        assert fid in [x["id"] for x in c.get("/foods", params={"user_id": uid}).json()]
        assert fid not in [x["id"] for x in c.get("/foods", params={"user_id": other}).json()]
        assert fid not in [x["id"] for x in c.get("/foods").json()]
        # same name is allowed for another user
        assert c.post("/foods", json={"user_id": other, "name": "Mum's Curry", "calories": 100}).status_code == 201

        # log by weight: 125 g of a 250 g / 350 kcal serving = 175 kcal
        e = c.post("/log", json={"user_id": uid, "food_id": fid, "grams": 125}).json()
        assert e["calories"] == 175 and e["servings"] == 0.5 and e["grams"] == 125
        # log a built-in reference ingredient by weight: 120 g banana = 106.8 -> 107 kcal
        e2 = c.post("/log", json={"user_id": uid, "ref": "Banana", "grams": 120}).json()
        assert e2["calories"] == 107
        # catalogue dishes have no weight
        dal = next(x for x in c.get("/foods").json() if x["name"] == "Dal Tadka")
        assert c.post("/log", json={"user_id": uid, "food_id": dal["id"], "grams": 100}).status_code == 422
        # cannot log another user's food
        assert c.post("/log", json={"user_id": other, "food_id": fid, "servings": 1}).status_code == 404

        today = c.get(f"/nutrition/{uid}/today").json()
        assert round(today["calories"]) == 282  # exact 175 + 106.8
        d = c.get(f"/log/{uid}/today").json()
        assert [x["name"] for x in d] == ["Banana", "Mum's Curry"]
        # undo / delete entry
        assert c.delete(f"/log/{d[0]['id']}", params={"user_id": other}).status_code == 404
        assert c.delete(f"/log/{d[0]['id']}", params={"user_id": uid}).status_code == 200
        assert c.get(f"/nutrition/{uid}/today").json()["calories"] == 175

        # own foods can be recommended (but reference ingredients never are)
        c.post("/ratings", json={"user_id": uid, "food_id": fid, "rating": 5})
        recs = c.get(f"/recommendations/{uid}", params={"limit": 20}).json()
        assert "Banana" not in [r["name"] for r in recs] and all(r["diet"] == "vegan" for r in recs)
        # only the owner can delete; deleting cleans the diary
        assert c.delete(f"/foods/{fid}", params={"user_id": other}).status_code == 403
        assert c.delete(f"/foods/{fid}", params={"user_id": uid}).status_code == 200
        assert c.get(f"/nutrition/{uid}/today").json()["calories"] == 0
        assert c.get("/foods", params={"user_id": 9999}).status_code == 404


def test_search_and_reference():
    with TestClient(app) as c:
        uid = _new_user(c)
        r = c.get("/search", params={"user_id": uid, "q": "banana"}).json()
        assert r[0]["name"] == "Banana" and r[0]["source"] == "reference" and r[0]["piece_g"] == 118
        r = c.get("/search", params={"user_id": uid, "q": "biryani"}).json()
        assert r[0]["source"] == "dish"
        assert c.get("/reference", params={"q": "chicken"}).json()[0]["calories"] == 165


def test_quantity_parser():
    from app.reference import parse_items
    got = [(i["qty"], i["unit"], i["name"]) for i in parse_items("I ate 200g rice and 2 eggs, banana 120 g")]
    assert got == [(200.0, "g", "rice"), (2.0, None, "eggs"), (120.0, "g", "banana")]
    assert [(i["qty"], i["name"]) for i in parse_items("a banana")] == [(1, "banana")]


class _Block:
    def __init__(self, **kw): self.__dict__.update(kw)


class _FakeClient:
    """Scripted Claude: asks for a log, then answers using the tool result."""
    def __init__(self): self.calls = 0; self.messages = self; self.seen = []
    def create(self, **kw):
        self.calls += 1
        if self.calls == 1:
            return _Block(stop_reason="tool_use", content=[_Block(type="tool_use", id="t1", name="log_food", input={"name": "rice", "grams": 200})])
        self.seen = kw["messages"][-1]["content"][0]["content"]
        return _Block(stop_reason="end_turn", content=[_Block(type="text", text="Logged your rice.")])


def _chat(c, uid, text, history=None):
    msgs = (history or []) + [{"role": "user", "content": text}]
    return c.post("/chat", json={"user_id": uid, "messages": msgs}).json()


def test_assistant_claude_tool_loop(monkeypatch):
    from app.assistant import chat as run_chat
    from app.db import connect
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with TestClient(app) as c:
        uid = _new_user(c)
        conn = connect()
        user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        fake = _FakeClient()
        res = run_chat(conn, user, [{"role": "user", "content": "I had 200g rice"}], client=fake)
        conn.close()
        assert res["reply"] == "Logged your rice." and res["mode"] == "ai" and res["actions"] == ["logged"]
        assert "260" in fake.seen  # 200 g rice = 260 kcal, computed by the tool, not the model
        assert c.get(f"/nutrition/{uid}/today").json()["calories"] == 260


def test_assistant_offline_engine(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with TestClient(app) as c:
        uid = _new_user(c, "vegetarian")
        assert c.get("/assistant/status").json() == {"ai": False}

        r = _chat(c, uid, "I ate 200g rice and 2 eggs")
        assert r["mode"] == "offline" and r["actions"] == ["logged"]
        assert "260 kcal" in r["reply"] and "143 kcal" in r["reply"]   # 2 eggs = 100 g
        assert c.get(f"/nutrition/{uid}/today").json()["calories"] == 403

        r = _chat(c, uid, "how many calories in 150g banana")
        assert "134 kcal" in r["reply"]
        r = _chat(c, uid, "how many calories left?")
        assert "1597" in r["reply"]

        r = _chat(c, uid, "add food Mum's Curry 350 kcal 20g protein 40g carbs 10g fat 250g")
        assert r["actions"] == ["food_added"] and "vegetarian" in r["reply"]
        r = _chat(c, uid, "I ate 125g mum's curry")
        assert "175 kcal" in r["reply"]
        r = _chat(c, uid, "I ate 100g unobtainium")
        assert "don't know" in r["reply"]

        r = _chat(c, uid, "undo that")
        assert "Removed" in r["reply"]

        r = _chat(c, uid, "something high protein under 500 calories")
        assert r["recs"] and all(x["calories"] <= 500 and x["diet"] != "non-veg" for x in r["recs"])
        assert r["recs"] == sorted(r["recs"], key=lambda x: -x["protein"])
        r = _chat(c, uid, "I want something spicy")
        assert r["recs"] and all("spicy" in x["tags"] for x in r["recs"])

        before = c.get(f"/recommendations/{uid}").json()
        r = _chat(c, uid, "I love Chana Masala")
        assert r["actions"] == ["rated"] and "Chana Masala" in r["reply"]
        assert c.get(f"/analytics/{uid}").json()["cuisine_preferences"][0]["cuisine"] == "indian"
        assert 5 in c.get(f"/ratings/{uid}").json().values()
        assert before != c.get(f"/recommendations/{uid}").json()

        assert "calories" in _chat(c, uid, "hello")["reply"]
        assert c.post("/chat", json={"user_id": 999, "messages": [{"role": "user", "content": "hi"}]}).status_code == 404
        assert c.post("/chat", json={"user_id": uid, "messages": [{"role": "assistant", "content": "hi"}]}).status_code == 422


def test_migrates_old_database(tmp_path):
    import sqlite3
    from app.db import init_db, connect
    p = str(tmp_path / "old.db")
    old = sqlite3.connect(p)
    old.executescript("""
      CREATE TABLE foods (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, cuisine TEXT NOT NULL,
        diet TEXT NOT NULL, calories INTEGER NOT NULL, protein REAL NOT NULL, carbs REAL NOT NULL, fat REAL NOT NULL, tags TEXT NOT NULL DEFAULT '');
      CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, diet TEXT NOT NULL DEFAULT 'any', calorie_goal INTEGER NOT NULL DEFAULT 2000);
      CREATE TABLE ratings (user_id INTEGER, food_id INTEGER, rating INTEGER, PRIMARY KEY (user_id, food_id));
      CREATE TABLE meal_log (id INTEGER PRIMARY KEY, user_id INTEGER, food_id INTEGER, servings REAL DEFAULT 1, logged_at TEXT DEFAULT (datetime('now')));
      INSERT INTO foods (id,name,cuisine,diet,calories,protein,carbs,fat) VALUES (1,'Old Dish','x','vegan',100,1,1,1);
      INSERT INTO users (id,name) VALUES (1,'U');
      INSERT INTO meal_log (user_id,food_id,servings) VALUES (1,1,2);
    """)
    old.commit(); old.close()
    init_db(p)
    conn = connect(p)
    assert conn.execute("SELECT name, owner_id FROM foods WHERE id=1").fetchone()["name"] == "Old Dish"
    assert conn.execute("SELECT COUNT(*) n FROM foods").fetchone()["n"] > 30      # catalogue seeded
    assert conn.execute("SELECT servings, grams FROM meal_log").fetchone()["servings"] == 2
    init_db(p)  # idempotent
    conn.close()
