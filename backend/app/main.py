from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

from . import reference, service
from .assistant import chat as assistant_chat, llm_enabled
from .db import get_conn, init_db
from .service import ServiceError


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="TasteMatch API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ServiceError)
async def service_error(_, e: ServiceError):
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail": e.message}, status_code=e.status)


class UserIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    diet: Literal["any", "vegetarian", "vegan"] = "any"
    calorie_goal: int = Field(2000, ge=800, le=6000)


class GoalIn(BaseModel):
    calorie_goal: int = Field(ge=800, le=6000)


class RatingIn(BaseModel):
    user_id: int
    food_id: int
    rating: int = Field(ge=1, le=5)


class FoodIn(BaseModel):
    user_id: int
    name: str = Field(min_length=1, max_length=60)
    diet: Literal["vegan", "vegetarian", "non-veg"] = "vegan"
    serving_g: float | None = Field(None, gt=0, le=5000)
    calories: float = Field(ge=0, le=5000)
    protein: float = Field(0, ge=0, le=500)
    carbs: float = Field(0, ge=0, le=1000)
    fat: float = Field(0, ge=0, le=500)
    per100: bool = False   # True: the nutrition values are per 100 g, not per serving


class LogIn(BaseModel):
    user_id: int
    food_id: int | None = None
    ref: str | None = Field(None, max_length=60)        # name of a built-in reference food
    servings: float | None = Field(None, gt=0, le=50)
    grams: float | None = Field(None, gt=0, le=10000)

    @model_validator(mode="after")
    def _one_target(self):
        if self.food_id is None and not self.ref:
            raise ValueError("food_id or ref is required")
        return self


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class ChatIn(BaseModel):
    user_id: int
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)


def _user(conn, uid):
    u = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        raise HTTPException(404, "User not found")
    return u


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users", status_code=201)
def create_user(u: UserIn, conn=Depends(get_conn)):
    cur = conn.execute("INSERT INTO users (name,diet,calorie_goal) VALUES (?,?,?)", (u.name, u.diet, u.calorie_goal))
    conn.commit()
    return {"id": cur.lastrowid, **u.model_dump()}


@app.patch("/users/{user_id}/goal")
def update_goal(user_id: int, g: GoalIn, conn=Depends(get_conn)):
    _user(conn, user_id)
    conn.execute("UPDATE users SET calorie_goal=? WHERE id=?", (g.calorie_goal, user_id))
    conn.commit()
    return {"id": user_id, "calorie_goal": g.calorie_goal}


# ---- foods ----

@app.get("/foods")
def list_foods(user_id: int | None = None, conn=Depends(get_conn)):
    """Built-in catalogue; with user_id, also that user's own foods."""
    if user_id is not None:
        _user(conn, user_id)
    return service.list_foods(conn, user_id)


@app.post("/foods", status_code=201)
def add_food(f: FoodIn, conn=Depends(get_conn)):
    _user(conn, f.user_id)
    return service.create_food(conn, f.user_id, name=f.name, diet=f.diet, calories=f.calories, protein=f.protein,
                               carbs=f.carbs, fat=f.fat, serving_g=f.serving_g, per100=f.per100)


@app.delete("/foods/{food_id}")
def remove_food(food_id: int, user_id: int, conn=Depends(get_conn)):
    _user(conn, user_id)
    service.delete_food(conn, user_id, food_id)
    return {"ok": True}


@app.get("/search")
def search_foods(user_id: int, q: str = Query("", max_length=60), conn=Depends(get_conn)):
    """Catalogue + your foods + built-in reference, with nutrition for the stated basis weight."""
    _user(conn, user_id)
    return service.search(conn, user_id, q)


@app.get("/reference")
def reference_foods(q: str = Query("", max_length=60)):
    return reference.search(q) if q else reference.REFERENCE[:20]


# ---- ratings & recommendations ----

@app.post("/ratings", status_code=201)
def rate(r: RatingIn, conn=Depends(get_conn)):
    _user(conn, r.user_id)
    service.rate(conn, r.user_id, r.food_id, r.rating)
    return {"ok": True}


@app.get("/ratings/{user_id}")
def my_ratings(user_id: int, conn=Depends(get_conn)):
    _user(conn, user_id)
    return {r["food_id"]: r["rating"] for r in conn.execute("SELECT food_id, rating FROM ratings WHERE user_id=?", (user_id,))}


@app.get("/recommendations/{user_id}")
def recommendations(user_id: int, limit: int = Query(5, ge=1, le=20), max_calories: int | None = None, conn=Depends(get_conn)):
    return service.recommend_for(conn, _user(conn, user_id), max_calories, limit)


# ---- diary ----

@app.post("/log", status_code=201)
def log_meal(m: LogIn, conn=Depends(get_conn)):
    _user(conn, m.user_id)
    return service.log_entry(conn, m.user_id, food_id=m.food_id, ref_name=m.ref, grams=m.grams, servings=m.servings)


@app.get("/log/{user_id}/today")
def diary(user_id: int, conn=Depends(get_conn)):
    _user(conn, user_id)
    return service.diary_today(conn, user_id)


@app.delete("/log/{entry_id}")
def remove_entry(entry_id: int, user_id: int, conn=Depends(get_conn)):
    _user(conn, user_id)
    service.delete_entry(conn, user_id, entry_id)
    return {"ok": True}


@app.get("/nutrition/{user_id}/today")
def today(user_id: int, conn=Depends(get_conn)):
    return service.today_totals(conn, _user(conn, user_id))


@app.get("/analytics/{user_id}")
def analytics(user_id: int, conn=Depends(get_conn)):
    _user(conn, user_id)
    cuisines = conn.execute(
        """SELECT f.cuisine, ROUND(AVG(r.rating),2) avg_rating, COUNT(*) n
           FROM ratings r JOIN foods f ON f.id=r.food_id WHERE r.user_id=? AND f.cuisine!='custom'
           GROUP BY f.cuisine ORDER BY avg_rating DESC, n DESC""", (user_id,)).fetchall()
    daily = conn.execute(
        """SELECT date(l.logged_at) day, ROUND(SUM(f.calories*l.servings)) calories,
                  ROUND(SUM(f.protein*l.servings)) protein
           FROM meal_log l JOIN foods f ON f.id=l.food_id
           WHERE l.user_id=? AND l.logged_at >= datetime('now','-6 days')
           GROUP BY day ORDER BY day""", (user_id,)).fetchall()
    return {"cuisine_preferences": [dict(r) for r in cuisines], "daily_calories": [dict(r) for r in daily]}


# ---- assistant ----

@app.get("/assistant/status")
def assistant_status():
    return {"ai": llm_enabled()}


@app.post("/chat")
def chat(c: ChatIn, conn=Depends(get_conn)):
    u = _user(conn, c.user_id)
    if c.messages[-1].role != "user":
        raise HTTPException(422, "Last message must be from the user")
    return assistant_chat(conn, u, [m.model_dump() for m in c.messages])
