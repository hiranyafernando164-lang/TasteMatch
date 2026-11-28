import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { Icon } from "./components";

const HELLO = {
  role: "assistant",
  content: "Hi, I'm TasteBot. I can suggest meals, log what you ate by weight, look up calories, and save your own foods. What would you like?",
};
const STARTERS = ["What should I eat tonight?", "High protein under 500 calories", "I ate 200g rice and 2 eggs", "How many calories do I have left?"];

export function ChatDock({ open, onClose, userId, onActions, onLogRec }) {
  const [msgs, setMsgs] = useState([HELLO]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);
  const input = useRef(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy, open]);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => {
    if (!open) return;
    const h = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [open, onClose]);

  const send = async (content) => {
    content = content.trim();
    if (!content || busy) return;
    const history = [...msgs, { role: "user", content }];
    setMsgs(history); setText(""); setBusy(true);
    try {
      // The greeting is UI-only; the model sees real turns.
      const res = await api.chat(userId, history.filter((m) => m !== HELLO).map(({ role, content }) => ({ role, content })));
      setMsgs([...history, { role: "assistant", content: res.reply, recs: res.recs, note: res.note, mode: res.mode }]);
      if (res.actions?.length) onActions(res.actions);
    } catch (e) {
      setMsgs([...history, { role: "assistant", content: "Sorry, I couldn't connect just now. Please try again in a moment.", error: true }]);
    } finally { setBusy(false); }
  };

  return (
    <aside className={open ? "chat open" : "chat"} aria-label="TasteBot chat" aria-hidden={!open}>
      <div className="chat-head">
        <div className="chat-title">
          <span className="bot-avatar" aria-hidden="true">🍽️</span>
          <div><strong>TasteBot</strong><small>Your nutrition assistant</small></div>
        </div>
        <button className="icon-btn" onClick={onClose} aria-label="Close chat"><Icon name="x" size={18} /></button>
      </div>
      <div className="chat-log" aria-live="polite">
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <p className="bubble">{m.content}</p>
            {m.note && <p className="chat-note">{m.note}</p>}
            {m.recs?.length > 0 && (
              <ul className="mini-recs">
                {m.recs.map((r) => (
                  <li key={r.id}>
                    <div><strong>{r.name}</strong><small>{r.calories} kcal · {r.protein} g protein</small></div>
                    <button className="primary small" onClick={() => onLogRec(r)}>Log</button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
        {busy && <div className="msg assistant"><p className="bubble typing" aria-label="TasteBot is typing"><i /><i /><i /></p></div>}
        {msgs.length === 1 && <div className="starters">{STARTERS.map((s) => <button key={s} className="chip" onClick={() => send(s)}>{s}</button>)}</div>}
        <div ref={end} />
      </div>
      <form className="chat-form" onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <input ref={input} value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask, or say what you ate..." maxLength={2000} aria-label="Message TasteBot" />
        <button className="primary" disabled={busy || !text.trim()} aria-label="Send"><Icon name="send" size={18} /></button>
      </form>
    </aside>
  );
}
