"use client";

import { useMemo, useRef, useState } from "react";
import { createBot, type Entry, type Reply } from "@/lib/bot";
import { type Piece, Vault } from "@/lib/vault";

const SAMPLES = [
  "Patient: Maria Delgado, DOB 04/12/1981, MRN A-883120. Call her on (704) 555-0142.",
  "My card 4111 1111 1111 1111 was charged twice, email me at sam.r@mailbox.example",
  "db_password=hunter2-prod and the server is 203.0.113.42",
  "Can it stop a rogue AI agent?",
];

type Turn = { pieces: Piece[]; reply: Reply; hidden: number };

export function TrustBot({ entries, focus }: { entries: Entry[]; focus?: boolean }) {
  const bot = useMemo(() => createBot(entries), [entries]);
  const vault = useRef<Vault | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");

  function send(message: string) {
    if (!message.trim()) return;
    vault.current ??= new Vault();
    const pieces = vault.current.hide(message);
    const hidden = pieces.filter((p) => p.kind).length;
    let reply = bot(pieces.filter((p) => !p.kind).map((p) => p.text).join(" "));
    if (hidden && !reply.known) {
      reply = {
        known: true,
        text: `I found ${hidden} private ${hidden === 1 ? "value" : "values"}. An AI model would receive ${hidden === 1 ? "a code" : "codes"} instead. Check the text for anything I missed: these are the built-in patterns alone, and they often miss names in ordinary sentences.`,
        link: { label: "How often it misses", url: "/tests" },
      };
    }
    setTurns((t) => [...t, { pieces, reply, hidden }]);
    setText("");
  }

  return (
    <div className="bot">
      <form onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <label htmlFor="bot-message">Type a question, or something private you have made up</label>
        <textarea
          id="bot-message" rows={3} autoFocus={focus} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(text); }
          }}
        />
        <div className="row">
          <button className="btn" type="submit">Send</button>
          {turns.length > 0 && (
            <button className="btn plain" type="button" onClick={() => { vault.current = null; setTurns([]); }}>Clear</button>
          )}
        </div>
      </form>
      {turns.length === 0 && (
        <div className="samples">
          <p className="soft">Or try one of these:</p>
          {SAMPLES.map((s) => <button key={s} type="button" onClick={() => send(s)}>{s}</button>)}
        </div>
      )}
      <ol aria-live="polite">
        {[...turns].reverse().map((t, i) => (
          <li key={turns.length - i}>
            <div className="swap">
              <div className="status">
                <h3>You typed</h3>
                <p>{t.pieces.map((p, n) => (p.kind ? <mark key={n}>{p.text}</mark> : p.text))}</p>
              </div>
              <div className="status">
                <h3>An AI model would receive</h3>
                <p>{t.pieces.map((p, n) => (p.kind ? <code key={n}>{p.token}</code> : p.text))}</p>
              </div>
            </div>
            <p className="reply">
              <strong>Trust Bot:</strong> {t.reply.text}{" "}
              {t.reply.link && <a className="link" href={t.reply.link.url}>{t.reply.link.label}</a>}
            </p>
          </li>
        ))}
      </ol>
    </div>
  );
}
