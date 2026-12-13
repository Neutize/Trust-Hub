"use client";

import { entries } from "@/lib/bot-entries";
import { TrustBot } from "./trust-bot";

/** Loaded only when a visitor opens the bot, so other pages stay light. */
export default function BotPanel() {
  return <TrustBot entries={entries} focus />;
}
