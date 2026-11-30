# 🍽️ TasteMatch — AI-Powered Food Recommendation & Nutrition Analytics System

<div align="center">

**Discover food that matches your taste, dietary preferences, and nutritional goals.**

An intelligent food recommendation and nutrition tracking platform powered by Machine Learning and AI.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-Build_Tool-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vite.dev/)
[![Scikit Learn](https://img.shields.io/badge/Scikit--Learn-Machine_Learning-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

[Explore Features](#-features) · [Screenshots](#-application-screenshots) · [Installation](#-installation-and-setup) · [Architecture](#-system-architecture)

</div>

---

## 📌 Project Overview

**TasteMatch** is an AI-powered food recommendation and nutrition analytics platform designed to help users discover meals that match their personal taste preferences, dietary requirements, and nutritional goals.

Unlike traditional food recommendation applications, TasteMatch combines machine learning-based recommendations with personalized nutrition tracking and an intelligent conversational assistant.

Users can rate foods, receive personalized meal recommendations, track daily calorie and macronutrient intake, manage custom foods, and explore their eating habits through interactive analytics.

The platform also introduces **TasteBot**, an AI-powered food assistant that helps users interact with the application through natural language.

## 📸 Application Screenshots

The following screenshots show the main screens of TasteMatch.

### Welcome & Profile Setup
Create a profile, choose how you eat (anything, vegetarian or vegan) and set a daily calorie goal.
<<<<<<< HEAD
![Welcome and profile setup](./screenshots/01_dashboard.png)
=======

![Welcome and profile setup](docs/screenshots/01_dashboard.png)
>>>>>>> 82e0147 (Update README documentation)

### Daily Calorie Calculator
Not sure what your goal should be? Enter your age, height, current and target weight and activity level to get a suggested daily calorie target.
![Daily calorie calculator](docs/screenshots/02_BMI_cal.png)

### Personalized Food Recommendations
Meals ranked for your taste and diet, each with calories, a protein / carbs / fat breakdown, and a one-click **Log meal** button.

![Personalized food recommendations](docs/screenshots/03_Food_Recommendation.png)

### Food Diary & Meal Tracking
Search dishes, your own foods and common ingredients, log them by grams or servings, and see today's calories and macros.

![Food diary and meal tracking](docs/screenshots/Food_Diary.png)

### My Foods — Custom Food Management
Add any food you eat with its serving weight and nutrition values (per serving or per 100 g).

![Custom food management](docs/screenshots/My_Food.png)

### Nutrition Analytics
Track your seven-day calorie trend, average protein, days logged and favourite cuisines.

![Nutrition analytics](docs/screenshots/06_analytics.png)

### TasteBot — AI Food Assistant
Chat to get recommendations, log meals, look up calories, and save your own foods.

![TasteBot AI assistant](docs/screenshots/TasteBot_AI_Assistant.png)
---

## ✨ Features

### 🍱 Personalized Food Recommendations
- Machine learning-based food recommendation engine.
- Content-based filtering using food characteristics and nutritional information.
- Recommendations based on individual food ratings.
- Disliked foods influence recommendations.
- Explainable recommendations showing similarities to previously liked foods.
- Cold-start handling for new users.

### 🥗 Nutrition & Calorie Tracking
- Track daily calorie consumption.
- Monitor protein, carbohydrates, and fat intake.
- View remaining calories based on personal goals.
- Log meals using grams or servings.
- Preview nutritional values before logging meals.
- Delete incorrect meal entries.
- Estimate a daily calorie goal with the built-in calorie calculator.

### 🤖 TasteBot — AI Food Assistant
- Conversational food and nutrition assistant.
- Natural-language food logging.
- Nutrition lookup and calorie calculations.
- Personalized food recommendations.
- Food rating through conversations.
- Add custom foods using chat.
- Undo incorrect food logging actions.
- Optional Claude API integration.
- Offline intent-processing functionality when an API key is unavailable.

### 📊 Nutrition Analytics
- Analyze personal food preferences.
- Identify favorite cuisines.
- Monitor seven-day calorie consumption trends.
- View nutritional intake against daily goals.

### 🥑 Custom Food Management
- Add personally selected food items.
- Enter nutritional values per serving or per 100 g.
- Search and manage custom foods.
- Include custom foods in meal logging and recommendations.

### 🎯 Dietary Preferences & Restrictions
- Vegetarian food filtering.
- Vegan food filtering.
- Per-meal calorie limits.
- Recommendations based on dietary preferences.

---

## 🧠 Machine Learning Approach

TasteMatch uses a hybrid content-based recommendation approach.

### Recommendation Workflow

1. **Food Feature Extraction** — Extract textual food characteristics such as cuisine, dietary category, and tags.
2. **TF-IDF Vectorization** — Convert textual food information into numerical feature vectors.
3. **Nutritional Feature Scaling** — Scale calories, protein, carbohydrates, and fat using Min-Max scaling.
4. **User Preference Modeling** — Construct a personalized user profile using previously rated foods.
5. **Similarity Calculation** — Apply cosine similarity to compare food candidates with the user's preference profile.
6. **Recommendation Ranking** — Rank suitable foods based on preference similarity and dietary constraints.
7. **Personalized Results** — Present recommendations with explanations.

### Recommendation Formula

The user preference profile is constructed using rating-weighted food vectors:

`User Profile = Σ (Rating - 3) × Food Vector`

Cosine similarity is then used to identify foods that are most similar to the user's preferences.

### Cold-Start Handling

For new users without sufficient food ratings, TasteMatch provides popular and protein-dense food suggestions until enough preference information becomes available.

---

## 🏗️ System Architecture

TasteMatch follows a frontend-backend architecture where the React application communicates with a Python FastAPI backend through REST API endpoints.

```mermaid
flowchart TD
    A[User / Browser] --> B[React + Vite Frontend]
    B -->|REST API Requests| C[FastAPI Backend]

    C --> D[Recommendation Engine]
    C --> E[TasteBot AI Assistant]
    C --> F[Nutrition Tracking]
    C --> G[Analytics Engine]

    D --> H[Scikit-learn]
    E --> I[Claude API / Offline Engine]

    C --> J[(SQLite Database)]
    J --> K[Users]
    J --> L[Food Catalogue]
    J --> M[Ratings]
    J --> N[Meal Logs]
```

---

## 🛠️ Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React | User interface development |
| Vite | Frontend development and build tool |
| JavaScript | Application functionality |
| CSS | Styling and responsive interface |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API development |
| Uvicorn | ASGI application server |
| SQLite | Relational database |
| SQL | Database operations |
| Pydantic | Data validation |

### Machine Learning & AI

| Technology | Purpose |
|---|---|
| Scikit-learn | Machine learning and recommendation algorithms |
| TF-IDF | Text feature extraction |
| Cosine Similarity | Food similarity calculation |
| Pandas | Data processing |
| NumPy | Numerical operations |
| Anthropic Claude API | Optional AI assistant integration |

### Testing & Development

| Technology | Purpose |
|---|---|
| Pytest | Backend testing |
| Git | Version control |
| GitHub | Source code management |
| GitHub Actions | Continuous integration |

---

## 📂 Project Structure

```text
TasteMatch/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── assistant.py
│   │   ├── db.py
│   │   ├── main.py
│   │   ├── recommender.py
│   │   ├── reference.py
│   │   ├── schema.sql
│   │   ├── seed.py
│   │   └── service.py
│   │
│   ├── tests/
│   │   └── test_api.py
│   │
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── calc.js
│   │   ├── chat.jsx
│   │   ├── components.jsx
│   │   ├── emoji.js
│   │   ├── main.jsx
│   │   ├── pages.jsx
│   │   └── styles.css
│   │
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── docs/
│   └── screenshots/
│       ├── 01-welcome.png
│       ├── 02-calorie-calculator.png
│       ├── 03-recommendations.png
│       ├── 04-food-diary.png
│       ├── 05-my-foods.png
│       ├── 06-analytics.png
│       └── 07-tastebot.png
│
├── .gitignore
├── LICENSE
└── README.md
```

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure the following tools are installed:

- Python 3.10 or higher
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/hiranyafernando164-lang/TasteMatch.git

cd TasteMatch
```

### 2. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```bash
.venv\Scripts\activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

Start the FastAPI server:

```bash
python -m uvicorn app.main:app --reload
```

Backend API:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend application:

`http://localhost:5173`

### 4. Enable TasteBot AI (Optional)

TasteBot supports an optional Anthropic Claude API integration.

On Windows PowerShell:

```powershell
$env:ANTHROPIC_API_KEY="your_api_key"
```

Optional model override:

```powershell
$env:TASTEMATCH_MODEL="your_model_name"
```

Without an API key, TasteBot can still use its built-in offline intent engine.

---

## 🔗 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/users` | Create user profile |
| GET | `/foods` | Retrieve food catalogue |
| POST | `/ratings` | Rate a food |
| GET | `/recommendations/{user_id}` | Get personalized recommendations |
| POST | `/log` | Log a meal |
| GET | `/nutrition/{user_id}/today` | Get daily nutrition summary |
| GET/POST | `/foods` | Retrieve or add custom foods |
| DELETE | `/foods/{id}` | Delete custom food |
| GET | `/search` | Search foods and ingredients |
| GET | `/reference` | Get nutritional reference data |
| GET | `/ratings/{user_id}` | Retrieve food ratings |
| GET | `/log/{user_id}/today` | Retrieve today's meal entries |
| DELETE | `/log/{id}` | Delete a meal entry |
| POST | `/chat` | Interact with TasteBot |
| GET | `/assistant/status` | Check AI assistant status |
| GET | `/analytics/{user_id}` | Retrieve preference and calorie analytics |

---

## 🧪 Testing

TasteMatch uses Pytest for backend testing.

Run the tests using:

```bash
cd backend

python -m pytest -q
```

---

## 🚀 Future Enhancements

Potential improvements for future versions include:

- Collaborative filtering for improved recommendations.
- Integration with larger nutritional datasets such as USDA FoodData Central.
- User authentication and account management.
- Docker-based deployment.
- Cloud deployment and production hosting.
- Streaming responses for TasteBot.
- Expanded nutrition analytics and visualizations.

---

## 📜 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## 👩‍💻 Author

**Nethmi Fernando**

GitHub: [@hiranyafernando164-lang](https://github.com/hiranyafernando164-lang)

---

<div align="center">

**TasteMatch — Eat Smart. Discover More. Live Better. 🍽️**

⭐ If you find this project interesting, consider giving the repository a star!

</div>
