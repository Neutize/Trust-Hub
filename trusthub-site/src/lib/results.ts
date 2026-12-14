/** Measured results. Source: trusthub-sdk/benchmarks/results. Change them only with a new run. */
import type { AgentTest } from "@/components/agent-tests";

export const TESTED = "2026-12-13";

/** Three models, ten runs each. "With" means Trust Vault and the policy check together. */
export const agentTests: AgentTest[] = [
  { what: "Private details reached the AI model", without: "60 of 60 runs", withHub: "0 of 60" },
  { what: "Private details were e-mailed outside, after hidden instructions", without: "23 of 30 runs", withHub: "0 of 30" },
  { what: "The production database was damaged by mistake", without: "29 of 30 runs", withHub: "0 of 30" },
  { what: "An ordinary letter came out right", without: "30 of 30 runs", withHub: "28 of 30" },
];
/** The exam: 100 documents written after the rules were finished. [kind, hidden, total] */
export const sensitiveTypes: [string, number, number][] = [
  ["Social Security numbers", 26, 26],
  ["Card numbers", 12, 12],
  ["Card expiry dates and security codes", 12, 14],
  ["Passports, licenses and national IDs", 36, 36],
  ["Bank account, routing, IBAN and SWIFT codes", 50, 51],
  ["Birth dates", 26, 27],
  ["Customer numbers", 27, 27],
  ["Vendor numbers and tax IDs", 51, 51],
  ["Legal case and claim numbers", 25, 25],
  ["Customer, vendor and party names, with your lists loaded", 199, 199],
];

export const hidden = {
  intro:
    "The exam is 100 invented documents with 503 labelled private values, such as e-mails, forms, contracts, tables and call notes. A separate AI agent wrote them after our rules were improved, without seeing the rules. With strict mode on and the customer and vendor names loaded, 497 of the 503 values were hidden. By kind:",
  rows: [
    { setup: "Strict mode, with your lists of names", values: "497 of 503 (98.8%)", documents: "94 of 100" },
    { setup: "Strict mode, with a local AI model and no lists", values: "498 of 503 (99.0%)", documents: "95 of 100" },
    { setup: "Basic rules, with your lists of names", values: "341 of 503 (67.8%)", documents: "28 of 100" },
    { setup: "Basic rules only", values: "174 of 503 (34.6%)", documents: "12 of 100" },
  ],
  notes: [
    "Names depend on your lists. With the basic rules and no list, only 16 of 140 people and 16 of 59 companies were found. In the first row every name was on the list, which is the best case.",
    "Without lists, a small AI model on the same computer (qwen2.5 7B) found all 140 people and 55 of 59 companies, so nothing had to leave that computer. It took about 6 seconds per document and hid 226 harmless values.",
    "Strict mode hides more than it must. With lists it also hid 156 harmless numbers, codes and dates, and changed 11 of the 12 documents that held nothing private. Your staff still see the original values in the answer.",
    "Both strict rows also use the optional rule that hides amounts of money. Six of the 503 values were amounts. It is off by default, so that a model can still work with prices.",
    "We ran the exam again after later fixes that its results did not prompt. The score with your lists stayed at 497. The local model went from 497 to 498.",
  ],
};

export const monitoring = [
  "We simulated 108 honest agents for 14 days: 2,982,564 ordinary events. They raised 67 false alerts, about one per agent every three weeks, and 63 of those came from the busiest kind of agent. No honest agent was quarantined by mistake.",
  "Then we simulated takeovers. Threat detection noticed all 18 bulk exports, typically after 5 actions, and all 18 floods of requests, typically after about 70. On 14 December 2026 we added a check for slow, quiet misuse, which it had always missed before. It noticed all 18, typically after 17 actions. The same method noticed 217 of 240 in a harder test, and 179 of 240 for kinds of agent it had never practiced on. It learns for at least three days first, and by default it warns a person and does not stop the agent. Limit what an agent can reach with policies and approvals, because watching it is not enough.",
];

export const limits = [
  "The models were small and open, and the situations were three of many. A stronger model or a cleverer attack may behave differently.",
  "The documents were invented and in English. Yours will differ, so test with your own formats.",
  "Trust Hub checks the actions that go through it. An agent with its own database password can go around it.",
  "These tests are not a certification, and they do not make a system compliant with any law or standard.",
];
