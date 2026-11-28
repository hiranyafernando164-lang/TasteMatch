"""Hybrid content-based recommender.

Each food becomes a vector: TF-IDF of (cuisine + diet + tags) concatenated with
min-max scaled nutrition. A user profile is the rating-weighted average of the
vectors of foods they rated (rating - 3, so dislikes push the profile away).
Candidates are ranked by cosine similarity to that profile after diet and
calorie filters. New users with no signal get a popularity / protein-per-calorie
fallback (cold start).
"""
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

NUTRITION = ["calories", "protein", "carbs", "fat"]
ALLOWED = {"any": {"vegan", "vegetarian", "non-veg"}, "vegetarian": {"vegan", "vegetarian"}, "vegan": {"vegan"}}


def build_features(foods: pd.DataFrame) -> csr_matrix:
    text = (foods["cuisine"] + " " + foods["diet"] + " " + foods["tags"].str.replace(",", " ")).tolist()
    tfidf = TfidfVectorizer().fit_transform(text)
    nutrition = MinMaxScaler().fit_transform(foods[NUTRITION])
    return hstack([tfidf, csr_matrix(nutrition * 0.5)]).tocsr()


def recommend(foods: pd.DataFrame, ratings: pd.DataFrame, diet: str = "any",
              max_calories: float | None = None, limit: int = 5,
              global_avg: pd.Series | None = None, exclude_ids: set | None = None) -> list[dict]:
    foods = foods.reset_index(drop=True)
    X = build_features(foods)
    rated_ids = set(ratings["food_id"]) if len(ratings) else set()

    mask = foods["diet"].isin(ALLOWED[diet]) & ~foods["id"].isin(rated_ids)
    if exclude_ids:
        mask &= ~foods["id"].isin(exclude_ids)
    if max_calories:
        mask &= foods["calories"] <= max_calories
    cand = np.flatnonzero(mask.to_numpy())
    if len(cand) == 0:
        return []

    weights = np.array([], dtype=float)
    liked_idx = np.array([], dtype=int)
    if len(ratings):
        pos = {fid: i for i, fid in enumerate(foods["id"])}
        liked_idx = np.array([pos[f] for f in ratings["food_id"]])
        weights = ratings["rating"].to_numpy(dtype=float) - 3.0

    profile = (weights[:, None] * X[liked_idx].toarray()).sum(axis=0) if len(weights) else np.zeros(X.shape[1])

    if np.linalg.norm(profile) == 0:  # cold start
        pop = foods["id"].map(global_avg if global_avg is not None else {}).fillna(3.0).to_numpy()
        ppc = (foods["protein"] / foods["calories"].clip(lower=1)).to_numpy()
        score = 0.7 * pop / 5 + 0.3 * ppc / (ppc.max() or 1)
        order = cand[np.argsort(-score[cand])][:limit]
        return [_row(foods, i, score[i], "Popular and protein-rich pick to get you started") for i in order]

    sims = cosine_similarity(profile.reshape(1, -1), X).ravel()
    order = cand[np.argsort(-sims[cand])][:limit]
    liked_mask = weights > 0
    results = []
    for i in order:
        reason = "Matches your overall taste profile"
        if liked_mask.any():
            s = cosine_similarity(X[i], X[liked_idx[liked_mask]]).ravel()
            reason = f"Similar to {foods.loc[liked_idx[liked_mask][s.argmax()], 'name']}, which you liked"
        results.append(_row(foods, i, sims[i], reason))
    return results


def _row(foods, i, score, reason):
    r = foods.loc[i]
    return {"id": int(r["id"]), "name": r["name"], "cuisine": r["cuisine"], "diet": r["diet"],
            "calories": int(r["calories"]), "protein": float(r["protein"]), "carbs": float(r["carbs"]),
            "fat": float(r["fat"]), "tags": r["tags"], "custom": bool(pd.notna(r.get("owner_id"))), "score": round(float(score), 3), "reason": reason}
