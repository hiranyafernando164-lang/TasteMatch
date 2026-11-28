const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function req(path, options) {
  const res = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) {
    const raw = await res.text();
    let msg = raw;
    try {
      const d = JSON.parse(raw).detail;
      msg = typeof d === "string" ? d : Array.isArray(d) ? d.map((x) => `${(x.loc || []).slice(-1)[0] ?? "value"}: ${x.msg}`).join(", ") : raw;
    } catch { /* keep raw text */ }
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  return res.json();
}
const post = (path, body) => req(path, { method: "POST", body: JSON.stringify(body) });
const del = (path) => req(path, { method: "DELETE" });
const qs = (o) => Object.entries(o).filter(([, v]) => v != null && v !== "").map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join("&");

export const api = {
  createUser: (u) => post("/users", u),
  updateGoal: (id, calorie_goal) => req(`/users/${id}/goal`, { method: "PATCH", body: JSON.stringify({ calorie_goal }) }),
  foods: (user_id) => req(`/foods?${qs({ user_id })}`),
  addFood: (f) => post("/foods", f),
  deleteFood: (user_id, id) => del(`/foods/${id}?user_id=${user_id}`),
  search: (user_id, q) => req(`/search?${qs({ user_id, q })}`),
  reference: (q) => req(`/reference?${qs({ q })}`),
  ratings: (id) => req(`/ratings/${id}`),
  rate: (user_id, food_id, rating) => post("/ratings", { user_id, food_id, rating }),
  recommend: (id, maxCal) => req(`/recommendations/${id}?${qs({ limit: 6, max_calories: maxCal })}`),
  log: (body) => post("/log", body),
  diary: (id) => req(`/log/${id}/today`),
  deleteEntry: (user_id, id) => del(`/log/${id}?user_id=${user_id}`),
  today: (id) => req(`/nutrition/${id}/today`),
  analytics: (id) => req(`/analytics/${id}`),
  chat: (user_id, messages) => post("/chat", { user_id, messages }),
};
