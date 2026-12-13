"use client";

import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { useRef, useState } from "react";

const BotPanel = dynamic(() => import("./bot-panel"), { loading: () => <p className="soft">Loading…</p> });

/** Opens Trust Bot beside the page. Without JavaScript it is a link to /try. */
export function BotButton() {
  const [opened, setOpened] = useState(false);
  const panel = useRef<HTMLDialogElement>(null);
  const button = useRef<HTMLAnchorElement>(null);

  // It would repeat the bot on /try, and cover the send buttons on a phone on /contact
  if (["/try", "/contact"].includes(usePathname())) return null;

  function close() {
    panel.current?.close();
    button.current?.focus();
  }

  return (
    <>
      <a
        ref={button} className="btn ask" href="/try"
        onClick={(e) => {
          if (e.ctrlKey || e.metaKey || e.shiftKey) return;
          e.preventDefault();
          setOpened(true);
          panel.current?.show();
          panel.current?.querySelector("textarea")?.focus();
        }}
      >
        Ask Trust Bot
      </a>
      <dialog
        ref={panel} className="chat" aria-labelledby="bot-title"
        onKeyDown={(e) => { if (e.key === "Escape") close(); }}
      >
        <header>
          <h2 id="bot-title">Trust Bot</h2>
          <button type="button" onClick={close}>Close</button>
        </header>
        <div>
          <p className="soft">
            Ask about Trust Hub, or type made-up private details and watch them get hidden. It is a set
            of rules in your browser, not an AI model. Nothing you type is sent to us.
          </p>
          {opened && <BotPanel />}
        </div>
      </dialog>
    </>
  );
}
