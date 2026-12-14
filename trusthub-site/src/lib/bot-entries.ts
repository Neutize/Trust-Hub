import type { Entry } from "./bot";
import { CONTACT_EMAIL, contactUrl } from "./contact";
import { guides } from "./guides";
import { faqs, groups } from "./home";
import { agentTests } from "./results";
import { CONSOLE_URL, DOCS_URL, REPO_URL } from "./site";

/** Other ways people ask a listed question, by the start of the question. */
const ALSO: Record<string, string> = {
  "What is Universal": "explain overview product company purpose",
  "Can it stop a rogue": "misbehave dangerous delete database out of control block prevent harm",
  "Can an AI model work on": "private personal pii redact mask hide anonymize chatgpt leak without seeing miss",
  "Why does an AI agent need": "shared api key separate id",
  "Can we run it": "self-hosted self host on-premise on-prem private cloud docker container deploy install servers",
  "Is it FIPS": "certified certification compliance compliant hipaa cjis govramp stateramp soc2 audit approved quantum-safe",
  "How much": "price pricing cost plan subscription free pro enterprise trial pay",
  "Which agent": "langchain claude autogen crewai openai integration support framework",
};

const product: Record<string, string> = {
  "Trust Vault": "tokenize tokenization token code placeholder vault",
  ADR: "threat detection detect attack quarantine anomaly alert behavior",
  AARTS: "runtime check block action",
  Ledger: "log record history merkle",
};

const guideWords: Record<string, string> = {
  "post-quantum-signatures": "ml-dsa ml-kem quantum",
  "ai-agents-in-government": "agency federal state city county public sector cisa omb nist",
  "ai-agents-in-financial-services": "bank banking broker finra occ federal reserve insurance fintech credit union",
  "ai-agents-in-healthcare": "hospital clinic doctor patient medical phi baa business associate agreement health",
};

/** Everything Trust Bot can say. All of it is already on this site. */
export const entries: Entry[] = [
  ...faqs.map((f) => ({
    title: f.q, also: Object.entries(ALSO).find(([start]) => f.q.startsWith(start))?.[1],
    answer: f.a, link: { label: "Common questions", url: "/#faq" },
  })),
  ...groups.flatMap((g) => g.products).map((p) => ({
    title: p.name, also: product[p.name], answer: `${p.name}: ${p.text}`,
    link: { label: `${p.name} in the docs`, url: `${DOCS_URL}/docs/${p.doc}` },
  })),
  ...guides.map((g) => ({
    title: g.title, also: `${g.slug.replace(/-/g, " ")} ${guideWords[g.slug] ?? ""}`, answer: g.answer, link: { label: "Read the guide", url: `/guides/${g.slug}` },
  })),
  {
    title: "Test results and evidence", also: "proof prove benchmark accuracy accurate tested measured result show miss fail limits",
    answer: `${agentTests.map((t) => `${t.what}: ${t.without} without Trust Hub, ${t.withHub} with it.`).join(" ")} These are our own small tests, not an independent audit.`,
    link: { label: "All results, with the misses", url: "/tests" },
  },
  {
    title: "Break it, challenge, test kit", also: "hack attack bounty reward prize cash money researcher contribute contributor open source github red team vulnerability report",
    answer: "We invite researchers, AI labs and security companies to attack Trust Hub on their own machines and publish what they find. A merged fix or a broken claim earns public credit and one free year of Pro. Two open problems carry cash prizes, $1,500 in total. We pay no cash for bug reports. Please do not test against this website or our customers.",
    link: { label: "The challenge", url: `${REPO_URL}/blob/main/CHALLENGE.md` },
  },
  {
    title: "Python SDK", also: "pip install pypi download library package developer code license apache command line",
    answer: "The Python SDK and command line are open source under Apache 2.0, like the gateway and the console. The code is on GitHub. The SDK is not on PyPI yet.",
    link: { label: "Code on GitHub", url: REPO_URL },
  },
  {
    title: "Contact a person", also: "talk human sales support help email phone call demo meeting buy quote purchase order procurement",
    answer: `Write to ${CONTACT_EMAIL} and a person will answer.`,
    link: { label: "Contact us", url: contactUrl("plan") },
  },
  {
    title: "Start, sign up, create an account", also: "begin signup register login console organization getting started",
    answer: "Create an organization in the console. Community is free and needs no card.",
    link: { label: "Open the console", url: CONSOLE_URL },
  },
];
