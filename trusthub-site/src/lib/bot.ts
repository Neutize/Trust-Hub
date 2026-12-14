/**
 * Trust Bot: answers product questions with plain rules, no AI model.
 * It can only repeat what this site already says, or admit that it does not know.
 */

export interface Entry {
  title: string;
  /** Other words people use for this */
  also?: string;
  answer: string;
  link: { label: string; url: string };
}

const STOP = new Set(
  ("a an and are as at be by can could do does for from have has how i if in into is it its me my of on or our " +
   "please should so tell than that the their them there they this to us was we what when where which who why will " +
   "with would you your about any get give work trust hub universal use using make much many want wants know need like").split(" "),
);

const stem = (w: string) => w.replace(/(?:ies)$/, "y").replace(/(?:ing|ed|es|s|ion|ions)$/, (e) => (w.length - e.length > 3 ? "" : e)).replace(/e$/, "");
const words = (t: string) =>
  [...new Set((t.toLowerCase().replace(/[’']/g, "").match(/[a-z0-9]+(?:-[0-9]+)*/g) ?? []).filter((w) => !STOP.has(w)).map(stem))];

const SMALL_TALK: [RegExp, string][] = [
  [/^\s*(?:hi|hello|hey|good (?:morning|afternoon|evening))\b[^?]{0,20}$/i, "Hello. Ask me about Trust Hub, or type something private and see what an AI model would receive instead."],
  [/^\s*(?:thanks|thank you|thx|great|ok|okay|cool)\b[^?]{0,20}$/i, "You're welcome."],
  [/\b(?:are you|is this) (?:an? )?(?:ai|bot|human|person|real|llm|model|chatgpt|claude)\b|\bwho are you\b|\bwhat are you\b/i,
    "I'm Trust Bot: a set of rules running in your browser. I'm not an AI model, I only know what this website says, and nothing you type here is sent to us."],
];

export interface Reply {
  text: string;
  link?: Entry["link"];
  known: boolean;
}

export function createBot(entries: Entry[]) {
  const index = entries.map((entry) => ({
    entry, title: new Set(words(`${entry.title} ${entry.also ?? ""}`)), body: new Set(words(entry.answer)),
  }));
  // Rare words say more about what is being asked than common ones
  const weight = (w: string) => {
    const n = index.filter((e) => e.title.has(w) || e.body.has(w)).length;
    return Math.log(1 + entries.length / (n || 0.5));
  };

  return function reply(question: string): Reply {
    const talk = SMALL_TALK.find(([pattern]) => pattern.test(question));
    if (talk) return { text: talk[1], known: true };
    const asked = words(
      question
        .replace(/\bhow much\b/i, "price")
        .replace(/\bbanks\b/i, "brokers") // the customers, not "bank details"
        .replace(/^\s*what(?:'s| is| does)?\s+(?:universal )?trust ?hub(?: do)?\W*$/i, "explain overview"),
    );
    const total = asked.reduce((sum, w) => sum + weight(w), 0);
    const best = index
      .map((e) => ({
        entry: e.entry,
        score: asked.reduce((sum, w) => sum + weight(w) * (e.title.has(w) ? 1 : e.body.has(w) ? 0.35 : 0), 0) / (total || 1),
        titled: asked.some((w) => e.title.has(w)),
      }))
      .sort((a, b) => b.score - a.score)[0];
    if (!best || !best.titled || best.score < 0.4) {
      return { text: "I don't know. I can only answer from what this website says.", known: false };
    }
    return { text: best.entry.answer, link: best.entry.link, known: true };
  };
}
