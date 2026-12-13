"use client";

import { useEffect, useState } from "react";
import { CONTACT_EMAIL, TOPICS, type Topic } from "@/lib/contact";

/** Opens the message in the visitor's own e-mail. Nothing is sent to our server. */
export function ContactForm() {
  const [topic, setTopic] = useState<Topic>("plan");
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    const about = new URLSearchParams(window.location.search).get("about");
    if (about && Object.hasOwn(TOPICS, about)) setTopic(about as Topic);
  }, []);

  const to = encodeURIComponent(CONTACT_EMAIL);
  const subject = encodeURIComponent(TOPICS[topic].subject);
  const body = encodeURIComponent(message);
  const services = [
    ["Gmail", `https://mail.google.com/mail/?view=cm&fs=1&to=${to}&su=${subject}&body=${body}`],
    ["Outlook for work", `https://outlook.office.com/mail/deeplink/compose?to=${to}&subject=${subject}&body=${body}`],
    ["Outlook.com", `https://outlook.live.com/mail/0/deeplink/compose?to=${to}&subject=${subject}&body=${body}`],
  ];

  async function copy(text: string, what: string) {
    try {
      await navigator.clipboard.writeText(text);
      setStatus(`Copied ${what}.`);
    } catch {
      setStatus(`Your browser did not allow copying. Our address is ${CONTACT_EMAIL}.`);
    }
  }

  return (
    <div className="bot contact">
      <label htmlFor="topic">What is it about?</label>
      <select id="topic" value={topic} onChange={(e) => setTopic(e.target.value as Topic)}>
        {Object.entries(TOPICS).map(([key, t]) => <option key={key} value={key}>{t.label}</option>)}
      </select>
      <label htmlFor="message">Your message</label>
      <textarea
        id="message" rows={6} maxLength={1500} value={message} aria-describedby="message-note"
        onChange={(e) => setMessage(e.target.value)}
      />
      <p id="message-note" className="soft">Please leave out private data, passwords and keys.</p>
      <p className="step">Open it in your e-mail</p>
      <div className="row">
        {services.map(([name, url]) => (
          <a key={name} className="btn" href={url} target="_blank" rel="noopener noreferrer">{name}</a>
        ))}
        <a className="btn plain" href={`mailto:${CONTACT_EMAIL}?subject=${subject}&body=${body}`}>E-mail app on this device</a>
      </div>
      <p className="step">Or copy it</p>
      <div className="row">
        <button className="btn plain" type="button" onClick={() => copy(CONTACT_EMAIL, "our address")}>Copy our address</button>
        <button
          className="btn plain" type="button" disabled={!message.trim()}
          onClick={() => copy(`To: ${CONTACT_EMAIL}\nSubject: ${TOPICS[topic].subject}\n\n${message}`, "your message")}
        >
          Copy my message
        </button>
      </div>
      <p role="status" className="step">{status}</p>
    </div>
  );
}
