import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { DIETS, GoalCalculator, Icon, MacroBar, RateRow, RecCard, RecSkeleton, TodayRing, WeekChart, CuisineList } from "./components";
import { emojiFor, tintFor } from "./emoji";

const ALLOWED = { any: ["vegan", "vegetarian", "non-veg"], vegetarian: ["vegan", "vegetarian"], vegan: ["vegan"] };
const num = (v) => (v === "" || v == null ? NaN : Number(v));
const r1 = (n) => Math.round(n * 10) / 10;
const greeting = () => { const h = new Date().getHours(); return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"; };
const DIET_LABEL = { vegan: "Vegan", vegetarian: "Vegetarian", "non-veg": "Non-veg" };

export function DietBadge({ diet }) {
  return <span className={`diet diet-${diet}`}>{DIET_LABEL[diet] || diet}</span>;
}

/* ---------- Discover ---------- */

export function Discover({ user, today, recs, cap, setCap, ratedCount, foods, ratings, onRate, onLog, onChat, goDiary }) {
  const [query, setQuery] = useState("");
  const [showAll, setShowAll] = useState(false);
  const pool = foods.filter((f) => !f.ingredient && ALLOWED[user.diet].includes(f.diet) && f.name.toLowerCase().includes(query.toLowerCase()));
  const visible = showAll || query ? pool : pool.slice(0, 8);
  const eaten = today ? Math.round(today.calories) : 0;
  const pct = today ? Math.min(100, (today.calories / today.goal) * 100) : 0;
  return (
    <div className="stack">
      <section className="hero card">
        <div>
          <p className="eyebrow">{greeting()}, {user.name}</p>
          <h1>{today ? (today.remaining >= 0 ? `${Math.round(today.remaining)} kcal left today` : `${Math.round(-today.remaining)} kcal over today`) : "Loading your day"}</h1>
          <div className="meter" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100} aria-label="Calories eaten today">
            <span style={{ width: `${pct}%` }} className={today && today.remaining < 0 ? "over" : ""} />
          </div>
          <p className="sub">{eaten} of {user.calorie_goal} kcal eaten. <button className="link inline" onClick={goDiary}>Open diary</button></p>
        </div>
        <button className="primary" onClick={onChat}><Icon name="chat" size={16} /> Ask TasteBot what to eat</button>
      </section>

      <section>
        <div className="section-head">
          <div>
            <h2>Picked for you</h2>
            <p className="sub">{ratedCount ? `Ranked from the ${ratedCount} food${ratedCount > 1 ? "s" : ""} you rated.` : "Popular, protein-rich starters. Rate a few foods below to make these yours."}</p>
          </div>
          <label className="cap">
            <span>{cap >= 900 ? "No meal size limit" : `Up to ${cap} kcal per meal`}</span>
            <input type="range" min="200" max="900" step="50" value={cap} onChange={(e) => setCap(Number(e.target.value))} aria-label="Meal size limit in calories" />
          </label>
        </div>
        {recs === null ? <RecSkeleton /> : recs.length === 0 ? (
          <p className="empty">Nothing matches that limit. Raise the calorie limit to see more meals.</p>
        ) : (
          <div className="plates">{recs.map((r, i) => <RecCard key={r.id} rec={r} best={i === 0 && ratedCount > 0} onLog={onLog} />)}</div>
        )}
      </section>

      <section className="card pad">
        <div className="section-head">
          <div>
            <h2>Teach TasteMatch your taste</h2>
            <p className="sub">{ratedCount < 3 ? "Rate at least 3 foods so matches can reflect what you like." : "Rate more foods any time to sharpen your matches."}</p>
          </div>
          <input className="search" type="search" placeholder="Search foods" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search foods" />
        </div>
        {visible.length === 0 ? <p className="empty">No foods match "{query}".</p> : (
          <ul className="rate-list">{visible.map((f) => <RateRow key={f.id} food={f} value={ratings[f.id]} onRate={onRate} />)}</ul>
        )}
        {!query && pool.length > 8 && (
          <button className="link more" onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer foods" : `Show all ${pool.length} foods`}</button>
        )}
      </section>
    </div>
  );
}

/* ---------- Diary ---------- */

function NutriPreview({ n }) {
  return (
    <div className="preview" aria-live="polite">
      <strong>{Math.round(n.calories)}<small> kcal</small></strong>
      <span>{r1(n.protein)} g protein</span><span>{r1(n.carbs)} g carbs</span><span>{r1(n.fat)} g fat</span>
    </div>
  );
}

const SOURCE = { dish: "Dish", custom: "My food", reference: "Ingredient" };

function AddFood({ user, onAdd }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [sel, setSel] = useState(null);
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    const t = setTimeout(() => api.search(user.id, q).then(setResults).catch(() => setResults([])), 180);
    return () => clearTimeout(t);
  }, [q, user.id]);

  const byWeight = !!(sel && sel.basis_g);
  const amt = num(amount);
  const factor = sel && amt > 0 ? (byWeight ? amt / sel.basis_g : amt) : 0;
  const preview = sel ? Object.fromEntries(["calories", "protein", "carbs", "fat"].map((k) => [k, sel[k] * factor])) : null;

  const pick = (r) => { setSel(r); setAmount(String(r.basis_g ? (r.default_g || r.basis_g) : 1)); setErr(""); };
  const chips = !sel ? [] : byWeight
    ? [...(sel.piece_g ? [[`1 piece, ${sel.piece_g} g`, sel.piece_g]] : []), ...(sel.source === "custom" ? [[`1 serving, ${sel.basis_g} g`, sel.basis_g]] : []),
       ...[50, 100, 150, 200, 250].map((g) => [`${g} g`, g])]
    : [0.5, 1, 1.5, 2].map((s) => [`${s} serving${s === 1 ? "" : "s"}`, s]);

  const submit = async (e) => {
    e.preventDefault();
    if (!(amt > 0)) return;
    setBusy(true); setErr("");
    try {
      const body = { user_id: user.id, ...(sel.id ? { food_id: sel.id } : { ref: sel.name }), ...(byWeight ? { grams: amt } : { servings: amt }) };
      await onAdd(body, sel.name);
      setSel(null); setQ("");
    } catch (ex) { setErr(ex.message); } finally { setBusy(false); }
  };

  return (
    <section className="card pad addfood">
      <h2>Add to diary</h2>
      <p className="sub">Search a dish, one of your foods, or any common ingredient, then enter how much you ate.</p>
      <input className="search wide" type="search" placeholder="Try: rice, banana, chicken breast, biryani" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search foods to log" />
      {!sel ? (
        <ul className="picklist">
          {results.map((r) => (
            <li key={`${r.source}-${r.id ?? r.name}`}>
              <button onClick={() => pick(r)}>
                <span className="dot sm" style={{ background: tintFor(r.cuisine) }} aria-hidden="true">{emojiFor(r.name)}</span>
                <span className="pick-name"><strong>{r.name}</strong><small>{SOURCE[r.source]} · {r.basis_g ? `${r.calories} kcal per ${r.basis_g} g` : `${r.calories} kcal per serving`}</small></span>
                <Icon name="plus" size={16} />
              </button>
            </li>
          ))}
          {results.length === 0 && <li className="empty">No match. Add it under My foods and it will show up here.</li>}
        </ul>
      ) : (
        <form className="amount" onSubmit={submit}>
          <div className="amount-head">
            <strong>{sel.name}</strong>
            <button type="button" className="link" onClick={() => setSel(null)}>Change</button>
          </div>
          <label>{byWeight ? "How much did you eat?" : "How many servings?"}
            <span className="unit"><input type="number" inputMode="decimal" min="0" step={byWeight ? "5" : "0.25"} value={amount} onChange={(e) => setAmount(e.target.value)} autoFocus /><em>{byWeight ? "g" : "servings"}</em></span>
          </label>
          <div className="presets">{chips.map(([l, v]) => <button type="button" key={l} className={amt === v ? "chip chip-on" : "chip"} onClick={() => setAmount(String(v))}>{l}</button>)}</div>
          {preview && factor > 0 && <NutriPreview n={preview} />}
          {sel.source === "reference" && <p className="fineprint">Reference values are averages for prepared food; real products vary.</p>}
          {err && <p className="field-error">{err}</p>}
          <button className="primary" disabled={!(amt > 0) || busy}>{busy ? "Adding" : "Add to diary"}</button>
        </form>
      )}
    </section>
  );
}

export function Diary({ user, today, diary, onAdd, onDelete, onGoal, showCalc, setShowCalc }) {
  return (
    <div className="split">
      <AddFood user={user} onAdd={onAdd} />
      <aside className="card pad today">
        <h2>Today</h2>
        {today ? (
          <>
            <TodayRing today={today} />
            <p className="ring-sub">{Math.round(today.calories)} of {today.goal} kcal eaten</p>
            <dl className="macros">
              <div><dt><i className="p" />Protein</dt><dd>{Math.round(today.protein)} g</dd></div>
              <div><dt><i className="c" />Carbs</dt><dd>{Math.round(today.carbs)} g</dd></div>
              <div><dt><i className="f" />Fat</dt><dd>{Math.round(today.fat)} g</dd></div>
            </dl>
          </>
        ) : <div className="skeleton ring-skel" />}
        <h3 className="rule">Eaten today</h3>
        {diary.length === 0 ? <p className="empty">Nothing logged yet. Add your first meal.</p> : (
          <ul className="entries">
            {diary.map((e) => (
              <li key={e.id}>
                <div>
                  <strong>{e.name}</strong>
                  <small>{e.grams ? `${Math.round(e.grams)} g` : `${e.servings} serving${e.servings === 1 ? "" : "s"}`} · {e.protein} g protein</small>
                </div>
                <b>{Math.round(e.calories)} kcal</b>
                <button className="icon-btn" onClick={() => onDelete(e)} aria-label={`Remove ${e.name}`}><Icon name="trash" size={16} /></button>
              </li>
            ))}
          </ul>
        )}
        <button className="link goal-link" onClick={() => setShowCalc(!showCalc)}>{showCalc ? "Close calculator" : "Change daily goal"}</button>
        {showCalc && <GoalCalculator compact onUse={onGoal} />}
      </aside>
    </div>
  );
}

/* ---------- My foods ---------- */

function FoodForm({ user, onSave }) {
  const empty = { name: "", diet: user.diet === "any" ? "vegetarian" : user.diet, serving: "", basis: "serving", cal: "", p: "", c: "", f: "" };
  const [f, setF] = useState(empty);
  const [hints, setHints] = useState([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  useEffect(() => {
    if (f.name.trim().length < 2) { setHints([]); return; }
    const t = setTimeout(() => api.reference(f.name.trim()).then((r) => setHints(r.slice(0, 4))).catch(() => setHints([])), 200);
    return () => clearTimeout(t);
  }, [f.name]);

  const per100 = f.basis === "per100";
  const serving = num(f.serving);
  const cal = num(f.cal);
  const valid = f.name.trim() && cal >= 0 && (!per100 || serving > 0);
  const perServing = (v) => (per100 ? (num(v) || 0) * serving / 100 : num(v) || 0);

  const useRef = (item) => setF({ ...f, basis: "per100", serving: String(item.default_g), cal: String(item.calories), p: String(item.protein),
    c: String(item.carbs), f: String(item.fat), diet: item.diet });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErr("");
    try {
      await onSave({ name: f.name.trim(), diet: f.diet, serving_g: serving > 0 ? serving : null, calories: cal, protein: num(f.p) || 0,
        carbs: num(f.c) || 0, fat: num(f.f) || 0, per100 });
      setF(empty);
    } catch (ex) { setErr(ex.message); } finally { setBusy(false); }
  };

  const field = (k, label, unit, step = "1") => (
    <label>{label}<span className="unit"><input type="number" inputMode="decimal" min="0" step={step} value={f[k]} onChange={set(k)} /><em>{unit}</em></span></label>
  );
  return (
    <form className="card pad foodform" onSubmit={submit}>
      <h2>Add your own food</h2>
      <p className="sub">Anything you eat: home cooking, a brand, a restaurant dish. It will show up in your diary search and can be recommended to you.</p>
      <label>Food name
        <input value={f.name} onChange={set("name")} placeholder="e.g. Mum's chicken curry" maxLength={60} />
      </label>
      {hints.length > 0 && (
        <div className="hints">
          <small>Use typical values per 100 g:</small>
          {hints.map((h) => <button type="button" key={h.name} className="chip" onClick={() => useRef(h)}>{h.name}, {h.calories} kcal</button>)}
        </div>
      )}
      <fieldset>
        <legend>Diet</legend>
        <div className="seg">
          {DIETS.slice(1).concat([["non-veg", "Non-veg"]]).map(([v, l]) => (
            <label key={v} className={f.diet === v ? "seg-on" : ""}><input type="radio" name="fdiet" checked={f.diet === v} onChange={() => setF({ ...f, diet: v })} />{l}</label>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend>The numbers below are</legend>
        <div className="seg">
          {[["serving", "Per serving"], ["per100", "Per 100 g"]].map(([v, l]) => (
            <label key={v} className={f.basis === v ? "seg-on" : ""}><input type="radio" name="basis" checked={f.basis === v} onChange={() => setF({ ...f, basis: v })} />{l}</label>
          ))}
        </div>
      </fieldset>
      <div className="grid2">
        {field("serving", per100 ? "One serving weighs" : "Serving weight (optional)", "g", "5")}
        {field("cal", "Calories", "kcal")}
        {field("p", "Protein", "g", "0.1")}
        {field("c", "Carbs", "g", "0.1")}
        {field("f", "Fat", "g", "0.1")}
      </div>
      {!per100 && <p className="fineprint">Add the serving weight if you want to log this food by grams.</p>}
      {valid && <NutriPreview n={{ calories: perServing(f.cal), protein: perServing(f.p), carbs: perServing(f.c), fat: perServing(f.f) }} />}
      {err && <p className="field-error">{err}</p>}
      <button className="primary" disabled={!valid || busy}>{busy ? "Saving" : "Save food"}</button>
    </form>
  );
}

export function MyFoods({ user, foods, onSave, onDelete, onQuickLog }) {
  const mine = foods.filter((f) => f.custom && !f.ingredient);
  return (
    <div className="split">
      <FoodForm user={user} onSave={onSave} />
      <section className="card pad">
        <h2>Your foods <span className="count">{mine.length}</span></h2>
        {mine.length === 0 ? <p className="empty">Foods you add appear here. You can log them by weight in the diary.</p> : (
          <ul className="myfoods">
            {mine.map((f) => (
              <li key={f.id}>
                <div className="mf-main">
                  <strong>{f.name}</strong> <DietBadge diet={f.diet} />
                  <small>{f.calories} kcal{f.serving_g ? ` per ${f.serving_g} g` : " per serving"}</small>
                  <MacroBar p={f.protein} c={f.carbs} f={f.fat} />
                </div>
                <div className="mf-actions">
                  <button className="primary small" onClick={() => onQuickLog(f)}>Log 1 serving</button>
                  <button className="icon-btn" onClick={() => onDelete(f)} aria-label={`Delete ${f.name}`}><Icon name="trash" size={16} /></button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

/* ---------- Insights ---------- */

export function Insights({ user, today, stats }) {
  const daily = stats?.daily_calories || [];
  const logged = daily.filter((d) => d.calories > 0);
  const avg = logged.length ? Math.round(logged.reduce((s, d) => s + d.calories, 0) / logged.length) : null;
  const avgP = logged.length ? Math.round(logged.reduce((s, d) => s + (d.protein || 0), 0) / logged.length) : null;
  const tiles = useMemo(() => [
    ["Daily goal", `${user.calorie_goal} kcal`],
    ["7-day average", avg == null ? "No data yet" : `${avg} kcal`],
    ["Average protein", avgP == null ? "No data yet" : `${avgP} g / day`],
    ["Days logged", `${logged.length} of 7`],
  ], [user.calorie_goal, avg, avgP, logged.length]);
  return (
    <div className="stack">
      <div className="tiles">{tiles.map(([k, v]) => <div key={k} className="card tile"><small>{k}</small><strong>{v}</strong></div>)}</div>
      <div className="split even">
        <section className="card pad"><h2>Last 7 days</h2><WeekChart daily={daily} goal={today?.goal || user.calorie_goal} /></section>
        <section className="card pad"><h2>Cuisines you like</h2><CuisineList items={stats?.cuisine_preferences || []} /></section>
      </div>
    </div>
  );
}
