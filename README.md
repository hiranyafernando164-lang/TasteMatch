# TasteMatch – AI Food Recommendation System

TasteMatch recommends meals based on a user's taste and nutritional needs. Rate foods you know, get personalised suggestions that respect your diet and calorie budget, log what you eat, and see analytics on your preferences and intake.

![CI](https://github.com/YOUR_USERNAME/tastematch/actions/workflows/ci.yml/badge.svg)

## Features
- **Recommendation engine**: hybrid content-based ML (TF-IDF on cuisine/diet/tags + scaled nutrition, cosine similarity to a rating-weighted user profile). Dislikes push the profile away.
- **Cold start handling**: new users get popular, protein-dense picks until they rate a few foods.
- **Explainable results**: each suggestion says which liked food it resembles.
- **Calorie and macro tracking**: log meals, see remaining calories for the day.
- **Preference analytics**: favourite cuisines and 7-day calorie trend (SQL aggregations).
- **Your own foods**: add any food with its serving weight and nutrition (per serving or per 100 g). Your foods show up in search, can be logged by grams, and are recommended to you.
- **Weight-based diary**: log by grams or servings with a live calorie/macro preview, delete entries, see today's totals.
- **Built-in ingredient reference**: ~90 common foods per 100 g (rice, banana, chicken, eggs...), so "banana 120 g" works without typing numbers. Values are averages, not lab data.
- **TasteBot (AI assistant)**: docked chat. With an API key it uses Claude with tool use; every number comes from the app's own data. Without a key an offline intent engine still logs by weight ("I ate 200g rice and 2 eggs"), looks up calories, saves foods, rates dishes ("I love paneer tikka", which trains your recommendations), recommends with filters ("high protein under 500", "something spicy") and undoes mistakes.
- **Constraints**: vegetarian/vegan filtering and per-meal calorie cap.

## Tech stack
Python · FastAPI · Anthropic API (Claude) · pandas · scikit-learn · SQLite (SQL) · React (Vite) · pytest · GitHub Actions

## Architecture
```
React (Vite)  --REST-->  FastAPI  -->  recommender.py (scikit-learn)
                            |
                         SQLite (foods, users, ratings, meal_log)
```

## Run locally
**Backend (Windows PowerShell)**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload     # http://localhost:8000/docs
```
**Backend (macOS/Linux)**
```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && python -m uvicorn app.main:app --reload
```
**Frontend (new terminal)**
```bash
cd frontend && npm install && npm run dev   # http://localhost:5173
```
**Enable the AI assistant (optional)**
```bash
export ANTHROPIC_API_KEY=sk-ant-...      # PowerShell: $env:ANTHROPIC_API_KEY="sk-ant-..."
export TASTEMATCH_MODEL=claude-sonnet-5-5  # optional override
```
Run tests: `cd backend && python -m pytest -q` (existing databases are migrated automatically)

## API
| Method | Endpoint | Purpose |
|---|---|---|
| POST | /users | Create profile (diet, calorie goal) |
| GET | /foods | Food catalogue with nutrition |
| POST | /ratings | Rate a food 1-5 |
| GET | /recommendations/{user_id} | Personalised meals (`limit`, `max_calories`) |
| POST | /log | Log a food by `grams` or `servings` (`food_id` or reference `ref`) |
| GET | /nutrition/{user_id}/today | Calories and macros vs goal |
| GET/POST | /foods | Catalogue (+ your foods with `user_id`); create your own food |
| DELETE | /foods/{id} | Delete one of your foods |
| GET | /search | Search dishes, your foods and ingredients |
| GET | /reference | Built-in per-100 g nutrition reference |
| GET | /ratings/{user_id} | Your ratings |
| GET | /log/{user_id}/today | Today's diary entries |
| DELETE | /log/{id} | Remove a diary entry |
| POST | /chat | TasteBot: `{user_id, messages[]}` returns `{reply, actions, recs, mode}` |
| GET | /assistant/status | Whether the LLM is enabled |
| GET | /analytics/{user_id} | Cuisine preferences, 7-day calories |

## How the model works
1. Each food is a vector: TF-IDF of text features plus min-max scaled calories/protein/carbs/fat.
2. User profile = sum of (rating - 3) x food vector.
3. Candidates (unrated, diet-compatible, within calorie cap) are ranked by cosine similarity to the profile.

## How TasteBot works
Both engines share one toolbox: `get_recommendations`, `get_today`, `lookup_nutrition`, `log_food`, `add_custom_food`, `rate_food`, `undo_last_log`. With a key, Claude runs a tool-use loop over them; without one, an intent parser (using the food vocabulary in your database) calls the same tools. Diet limits are enforced inside the tools, so the model can't recommend or log around them. The tool loop is unit-tested with a scripted fake client (no network needed).

## Roadmap
- Streaming chat responses
- Collaborative filtering once there are enough users
- Larger dataset (USDA FoodData Central)
- Authentication, Docker, cloud deployment

## License
MIT
