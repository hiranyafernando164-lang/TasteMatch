import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { Banner, Header, Onboarding, Toast } from "./components";
import { ChatDock } from "./chat";
import { Diary, Discover, Insights, MyFoods } from "./pages";

const API_DOWN = "We couldn't connect just now. Please check your connection and try again.";
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage unavailable */ } };

export default function App() {
  const [user, setUser] = useState(() => read("tm_user", null));
  const [tab, setTab] = useState(() => read("tm_tab", "discover"));
  const [foods, setFoods] = useState([]);
  const [ratings, setRatings] = useState({});
  const [recs, setRecs] = useState(null);
  const [today, setToday] = useState(null);
  const [diary, setDiary] = useState([]);
  const [stats, setStats] = useState(null);
  const [cap, setCap] = useState(900);
  const [tasteVersion, setTasteVersion] = useState(0);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [showCalc, setShowCalc] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);

  const goTab = (t) => { setTab(t); save("tm_tab", t); window.scrollTo({ top: 0 }); };

  const signOut = useCallback(() => {
    try { localStorage.removeItem("tm_user"); } catch { /* ignore */ }
    setUser(null); setRatings({}); setRecs(null); setToday(null); setStats(null); setDiary([]); setFoods([]); setChatOpen(false);
  }, []);

  const fail = useCallback((e) => {
    if (e.status === 404 && /User not found/.test(e.message)) return signOut();
    setError(e.name === "TypeError" ? API_DOWN : `Something went wrong: ${e.message}`);
  }, [signOut]);

  const uid = user?.id;
  const refreshFoods = useCallback(() => { if (uid) api.foods(uid).then(setFoods).catch(fail); }, [uid, fail]);
  const refreshRatings = useCallback(() => { if (uid) api.ratings(uid).then(setRatings).catch(fail); }, [uid, fail]);
  const refreshDash = useCallback(() => {
    if (!uid) return;
    Promise.all([api.today(uid), api.diary(uid), api.analytics(uid)])
      .then(([t, d, a]) => { setToday(t); setDiary(d); setStats(a); }).catch(fail);
  }, [uid, fail]);

  useEffect(refreshFoods, [refreshFoods]);
  useEffect(refreshRatings, [refreshRatings]);
  useEffect(refreshDash, [refreshDash]);

  useEffect(() => {
    if (!uid) return;
    const t = setTimeout(() => {
      api.recommend(uid, cap >= 900 ? null : cap).then((r) => { setRecs(r); setError(""); }).catch(fail);
    }, 250);
    return () => clearTimeout(t);
  }, [uid, cap, tasteVersion, fail]);

  useEffect(() => { if (!toast) return; const t = setTimeout(() => setToast(""), 2800); return () => clearTimeout(t); }, [toast]);

  const create = async (profile) => {
    try {
      const u = await api.createUser(profile);
      save("tm_user", u);
      setUser(u); setError(""); setTab("discover");
    } catch (e) { fail(e); }
  };

  const rate = async (food, n) => {
    try {
      await api.rate(user.id, food.id, n);
      setRatings((r) => ({ ...r, [food.id]: n }));
      setTasteVersion((v) => v + 1);
      refreshDash();
    } catch (e) { fail(e); }
  };

  // Used by the diary form: throws so the form can show the message next to its fields.
  const addToDiary = async (body, name) => {
    const e = await api.log(body);
    setToast(`Added ${name}, ${e.calories} kcal`);
    refreshDash();
  };

  const logRec = async (rec) => {
    try {
      const e = await api.log({ user_id: user.id, food_id: rec.id, servings: 1 });
      setToast(`Logged ${rec.name}, ${e.calories} kcal`);
      refreshDash();
    } catch (e) { fail(e); }
  };

  const removeEntry = async (entry) => {
    try { await api.deleteEntry(user.id, entry.id); setToast(`Removed ${entry.name}`); refreshDash(); } catch (e) { fail(e); }
  };

  const saveFood = async (f) => {
    await api.addFood({ user_id: user.id, ...f });
    setToast(`Saved ${f.name}`);
    refreshFoods(); setTasteVersion((v) => v + 1);
  };

  const removeFood = async (food) => {
    if (!window.confirm(`Delete "${food.name}"? Diary entries and ratings that use it will be removed too.`)) return;
    try { await api.deleteFood(user.id, food.id); setToast(`Deleted ${food.name}`); refreshFoods(); refreshDash(); refreshRatings(); setTasteVersion((v) => v + 1); } catch (e) { fail(e); }
  };

  const changeGoal = async (goal) => {
    try {
      await api.updateGoal(user.id, goal);
      const next = { ...user, calorie_goal: goal };
      save("tm_user", next);
      setUser(next); setShowCalc(false); refreshDash();
      setToast(`Daily goal set to ${goal} kcal`);
    } catch (e) { fail(e); }
  };

  // Bot changed something on the server: refresh whatever it touched.
  const onBotActions = (actions) => {
    if (actions.includes("logged")) refreshDash();
    if (actions.includes("food_added")) { refreshFoods(); setTasteVersion((v) => v + 1); }
    if (actions.includes("rated")) { refreshRatings(); setTasteVersion((v) => v + 1); refreshDash(); }
  };

  if (!user) {
    return (<><Header /><main className="page"><Onboarding onDone={create} error={error} /></main></>);
  }

  const openChat = () => setChatOpen(true);
  const ratedCount = Object.keys(ratings).length;

  return (
    <>
      <Header user={user} tab={tab} onTab={goTab} onSwitch={signOut} onChat={openChat} chatOpen={chatOpen} />
      <main className={chatOpen ? "page with-chat" : "page"}>
        {error && <Banner onClose={() => setError("")}>{error}</Banner>}
        {tab === "discover" && (
          <Discover user={user} today={today} recs={recs} cap={cap} setCap={setCap} ratedCount={ratedCount} foods={foods}
            ratings={ratings} onRate={rate} onLog={logRec} onChat={openChat} goDiary={() => goTab("diary")} />
        )}
        {tab === "diary" && (
          <Diary user={user} today={today} diary={diary} onAdd={addToDiary} onDelete={removeEntry} onGoal={changeGoal}
            showCalc={showCalc} setShowCalc={setShowCalc} />
        )}
        {tab === "foods" && <MyFoods user={user} foods={foods} onSave={saveFood} onDelete={removeFood} onQuickLog={logRec} />}
        {tab === "insights" && <Insights user={user} today={today} stats={stats} />}
      </main>
      <ChatDock open={chatOpen} onClose={() => setChatOpen(false)} userId={user.id} onActions={onBotActions} onLogRec={logRec} />
      <Toast message={toast} />
    </>
  );
}
