import { useMemo, useState } from "react";
import { ACTIVITY, PACES, calcGoal, validate } from "./calc";
import { emojiFor, tintFor } from "./emoji";

export const DIETS = [["any", "Anything"], ["vegetarian", "Vegetarian"], ["vegan", "Vegan"]];
const COLORS = { protein: "#1D63DB", carbs: "#7CC4FF", fat: "#0B2A5B" };
const pretty = (s) => s.replace("-", " ");

export function Logo() {
  return (
    <span className="logo">
      <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
        <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#1550C0" /><stop offset="1" stopColor="#4FA0FF" /></linearGradient></defs>
        <circle cx="12" cy="12" r="11" fill="url(#lg)" />
        <circle cx="12" cy="12" r="6" fill="#fff" />
        <circle cx="12" cy="12" r="2.4" fill="#0B2A5B" />
      </svg>
      TasteMatch
    </span>
  );
}

export const TABS = [["discover", "Discover"], ["diary", "Diary"], ["foods", "My foods"], ["insights", "Insights"]];

export function Icon({ name, size = 18 }) {
  const p = {
    chat: "M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.5A8 8 0 1 1 21 12Z",
    trash: "M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3",
    plus: "M12 5v14M5 12h14",
    x: "M6 6l12 12M18 6 6 18",
    send: "M5 12h14M13 6l6 6-6 6",
    check: "M5 13l4 4L19 7",
  }[name];
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={p} />
    </svg>
  );
}

export function Header({ user, tab, onTab, onSwitch, onChat, chatOpen }) {
  return (
    <header className={chatOpen ? "topbar chat-on" : "topbar"}>
      <div className="topbar-in">
        <Logo />
        {user && (
          <nav className="tabs" aria-label="Sections">
            {TABS.map(([k, l]) => (
              <button key={k} className={tab === k ? "tab on" : "tab"} aria-current={tab === k ? "page" : undefined} onClick={() => onTab(k)}>{l}</button>
            ))}
          </nav>
        )}
        {user && (
          <div className="who">
            <button className="bot-btn" onClick={onChat} aria-label="Ask TasteBot"><Icon name="chat" size={16} /><span className="bot-label">Ask TasteBot</span></button>
            <span className="avatar" aria-hidden="true">{user.name.slice(0, 1).toUpperCase()}</span>
            <span className="who-name">{user.name}</span>
            <button className="link" onClick={onSwitch}>Switch</button>
          </div>
        )}
      </div>
    </header>
  );
}

export function Banner({ children, onClose }) {
  return (
    <div className="banner" role="alert">
      <span>{children}</span>
      {onClose && <button className="link" onClick={onClose}>Dismiss</button>}
    </div>
  );
}

export function Toast({ message }) {
  return message ? <div className="toast" role="status">{message}</div> : null;
}

export function Onboarding({ onDone, error }) {
  const [name, setName] = useState("");
  const [diet, setDiet] = useState("any");
  const [goal, setGoal] = useState(2000);
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try { await onDone({ name: name.trim(), diet, calorie_goal: Number(goal) }); } finally { setBusy(false); }
  };
  const bad = Number(goal) < 800 || Number(goal) > 6000;
  return (
    <section className="welcome">
      <div className="welcome-copy">
        <h1>Meals that fit your <span className="grad-text">taste</span> and your numbers.</h1>
        <p className="lede">Tell us a little about you, rate a few foods, and get meals ranked for you, with calories and macros tracked as you eat.</p>
        <form onSubmit={submit} className="form">
          <label>Your name
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Nethmi" autoFocus />
          </label>
          <fieldset>
            <legend>How do you eat?</legend>
            <div className="seg">
              {DIETS.map(([v, l]) => (
                <label key={v} className={diet === v ? "seg-on" : ""}>
                  <input type="radio" name="diet" value={v} checked={diet === v} onChange={() => setDiet(v)} />{l}
                </label>
              ))}
            </div>
          </fieldset>
          <label>Daily calorie goal
            <input type="number" min="800" max="6000" step="50" value={goal} onChange={(e) => setGoal(e.target.value)} aria-invalid={bad} />
            <span className="presets">
              {[1600, 2000, 2400].map((g) => (
                <button type="button" key={g} className={Number(goal) === g ? "chip chip-on" : "chip"} onClick={() => setGoal(g)}>{g} kcal</button>
              ))}
            </span>
            {bad && <span className="field-error">Enter a goal between 800 and 6000 kcal.</span>}
          </label>
          <GoalCalculator onUse={(g) => setGoal(g)} />
          {error && <Banner>{error}</Banner>}
          <button className="primary" disabled={!name.trim() || bad || busy}>{busy ? "Creating profile" : "Create my profile"}</button>
        </form>
      </div>
      <div className="welcome-art" aria-hidden="true">
        {["🍛", "🍣", "🥗", "🍕", "🌮", "🍜", "🥑"].map((e, i) => (
          <span key={i} className={`float f${i}`}>{e}</span>
        ))}
      </div>
    </section>
  );
}

export function GoalCalculator({ onUse, compact = false }) {
  const [open, setOpen] = useState(compact);
  const [f, setF] = useState({ sex: "female", age: "", height: "", weight: "", target: "", activity: "light", pace: "0.5" });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const filled = f.age && f.height && f.weight && f.target;
  const errors = useMemo(() => (filled ? validate(f) : {}), [f, filled]);
  const ready = filled && Object.keys(errors).length === 0;
  const r = useMemo(() => (ready ? calcGoal(f) : null), [f, ready]);

  if (!open) {
    return <button type="button" className="calc-open" onClick={() => setOpen(true)}>Not sure? Calculate my daily calories</button>;
  }
  const num = (k, label, unit, ph) => (
    <label>{label}
      <span className="unit"><input type="number" inputMode="decimal" value={f[k]} onChange={set(k)} placeholder={ph} aria-invalid={!!errors[k]} /><em>{unit}</em></span>
      {errors[k] && <span className="field-error">{errors[k]}</span>}
    </label>
  );
  return (
    <div className={compact ? "calc calc-compact" : "calc"}>
      {!compact && <div className="calc-head"><strong>Daily calorie calculator</strong><button type="button" className="link" onClick={() => setOpen(false)}>Close</button></div>}
      <div className="seg">
        {[["female", "Female"], ["male", "Male"]].map(([v, l]) => (
          <label key={v} className={f.sex === v ? "seg-on" : ""}>
            <input type="radio" name={compact ? "sex2" : "sex"} checked={f.sex === v} onChange={() => setF({ ...f, sex: v })} />{l}
          </label>
        ))}
      </div>
      <div className="calc-grid">
        {num("age", "Age", "years", "22")}
        {num("height", "Height", "cm", "160")}
        {num("weight", "Current weight", "kg", "65")}
        {num("target", "Target weight", "kg", "58")}
      </div>
      <label>How active are you?
        <select value={f.activity} onChange={set("activity")}>{ACTIVITY.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      </label>
      {r && r.direction !== "maintain" && (
        <label>How fast?
          <select value={f.pace} onChange={set("pace")}>{PACES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </label>
      )}
      {r ? (
        <div className="calc-result">
          <p className="calc-big"><strong>{r.goal}</strong> kcal per day</p>
          <p>
            {r.direction === "maintain"
              ? `This keeps your weight steady. Your body uses about ${r.tdee} kcal a day.`
              : `Your body uses about ${r.tdee} kcal a day. Eating ${r.goal} kcal helps you ${r.direction} ${r.diff} kg in about ${r.weeks} weeks.`}
          </p>
          {r.floored && <p className="calc-note">We stopped at the lowest safe daily amount, so this will take longer than the pace you picked.</p>}
          {r.targetBmi < 18.5 && <p className="calc-note">Your target weight is below the healthy range for your height. Please check it with a doctor or dietitian first.</p>}
          <button type="button" className="primary small" onClick={() => onUse(r.goal)}>Use {r.goal} kcal as my goal</button>
          <p className="fineprint">An estimate for adults, not medical advice.</p>
        </div>
      ) : <p className="fineprint">Fill in all four numbers to see your daily calories.</p>}
    </div>
  );
}

export function Stars({ value = 0, onChange, label }) {
  const [hover, setHover] = useState(0);
  const shown = hover || value;
  return (
    <div className="stars" role="group" aria-label={label} onMouseLeave={() => setHover(0)}>
      {[1, 2, 3, 4, 5].map((n) => (
        <button key={n} type="button" className={n <= shown ? "on" : ""} aria-label={`${n} out of 5`}
          aria-pressed={n === value} onMouseEnter={() => setHover(n)} onClick={() => onChange(n)}>★</button>
      ))}
    </div>
  );
}

export function MacroBar({ p, c, f }) {
  const kp = p * 4, kc = c * 4, kf = f * 9;
  return (
    <div className="macro">
      <div className="macro-bar" role="img" aria-label={`Protein ${p} g, carbs ${c} g, fat ${f} g`}>
        <span style={{ flex: kp, background: COLORS.protein }} />
        <span style={{ flex: kc, background: COLORS.carbs }} />
        <span style={{ flex: kf, background: COLORS.fat }} />
      </div>
      <div className="macro-legend">
        <span><i style={{ background: COLORS.protein }} />Protein {p}g</span>
        <span><i style={{ background: COLORS.carbs }} />Carbs {c}g</span>
        <span><i style={{ background: COLORS.fat }} />Fat {f}g</span>
      </div>
    </div>
  );
}

export function RecCard({ rec, best, onLog }) {
  return (
    <article className="plate">
      <div className="plate-art" style={{ background: tintFor(rec.cuisine) }}>
        <span className="plate-emoji" aria-hidden="true">{emojiFor(rec.name)}</span>
        {best && <span className="badge">Best match</span>}
        {rec.custom && <span className="badge alt">My food</span>}
      </div>
      <div className="plate-body">
        <h3>{rec.name}</h3>
        <p className="meta">{pretty(rec.cuisine)}, {pretty(rec.diet)}</p>
        <p className="reason">{rec.reason}</p>
        <MacroBar p={rec.protein} c={rec.carbs} f={rec.fat} />
        <div className="plate-foot">
          <strong>{rec.calories} kcal</strong>
          <button className="primary small" onClick={() => onLog(rec)}>Log meal</button>
        </div>
      </div>
    </article>
  );
}

export function RecSkeleton() {
  return <div className="plates">{[0, 1, 2].map((i) => <div key={i} className="plate skeleton" />)}</div>;
}

export function RateRow({ food, value, onRate }) {
  return (
    <li className="rate-row">
      <span className="dot" style={{ background: tintFor(food.cuisine) }} aria-hidden="true">{emojiFor(food.name)}</span>
      <div className="rate-info">
        <strong>{food.name}</strong>
        <span>{pretty(food.cuisine)}, {food.calories} kcal</span>
      </div>
      <Stars value={value} onChange={(n) => onRate(food, n)} label={`Rate ${food.name}`} />
    </li>
  );
}

export function TodayRing({ today }) {
  const size = 220, r = 88, C = 2 * Math.PI * r;
  const { calories, goal, protein, carbs, fat } = today;
  const kp = protein * 4, kc = carbs * 4, kf = fat * 9, sum = kp + kc + kf || 1;
  const used = Math.min(calories / goal, 1);
  let start = 0;
  const segs = [["protein", kp], ["carbs", kc], ["fat", kf]].map(([k, v]) => {
    const frac = (v / sum) * used;
    const seg = { k, len: frac * C, start };
    start += frac * C;
    return seg;
  });
  const left = Math.round(goal - calories);
  return (
    <div className="ring">
      <svg viewBox={`0 0 ${size} ${size}`} role="img" aria-label={`${Math.round(calories)} of ${goal} calories eaten today`}>
        <g transform={`rotate(-90 ${size / 2} ${size / 2})`}>
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--track)" strokeWidth="22" />
          {segs.map((s) => s.len > 0 && (
            <circle key={s.k} cx={size / 2} cy={size / 2} r={r} fill="none" stroke={COLORS[s.k]} strokeWidth="22"
              strokeDasharray={`${Math.max(s.len - 1.5, 0)} ${C}`} strokeDashoffset={-s.start} />
          ))}
        </g>
      </svg>
      <div className="ring-center">
        <strong>{Math.abs(left)}</strong>
        <span>{left >= 0 ? "kcal left today" : "kcal over goal"}</span>
      </div>
    </div>
  );
}

export function WeekChart({ daily, goal }) {
  const days = [...Array(7)].map((_, i) => {
    const d = new Date(Date.now() - (6 - i) * 864e5).toISOString().slice(0, 10);
    const hit = daily.find((x) => x.day === d);
    return { d, cal: hit ? hit.calories : 0, label: new Date(d + "T00:00:00Z").toLocaleDateString("en", { weekday: "short", timeZone: "UTC" }) };
  });
  const max = Math.max(goal, ...days.map((x) => x.cal)) * 1.05;
  return (
    <div className="week" role="img" aria-label="Calories eaten in the last 7 days">
      <div className="goal-line" style={{ bottom: `${(goal / max) * 100}%` }}><span>Goal</span></div>
      {days.map((x) => (
        <div key={x.d} className="week-col">
          <div className="week-bar"><span style={{ height: `${(x.cal / max) * 100}%` }} title={`${x.cal} kcal`} /></div>
          <small>{x.label}</small>
        </div>
      ))}
    </div>
  );
}

export function CuisineList({ items }) {
  if (!items.length) return <p className="empty">Rate a few foods to see which cuisines you like most.</p>;
  return (
    <ul className="cuisines">
      {items.slice(0, 5).map((c) => (
        <li key={c.cuisine}>
          <span>{pretty(c.cuisine)}</span>
          <div className="track"><div style={{ width: `${(c.avg_rating / 5) * 100}%` }} /></div>
          <b>{c.avg_rating}</b>
        </li>
      ))}
    </ul>
  );
}
