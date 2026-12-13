export const CONTACT_EMAIL = "smaan@ignite9.io";

/** What people write to us about. The key is used in links: /contact?about=sdk */
export const TOPICS = {
  plan: { label: "A plan for my organization", subject: "Trust Hub Enterprise" },
  sdk: { label: "Getting the SDK", subject: "Trust Hub SDK access" },
  kit: { label: "Getting the test kit", subject: "Trust Hub test kit" },
  problem: { label: "A problem with the product", subject: "Trust Hub support" },
  security: { label: "A security weakness I found", subject: "Security" },
  other: { label: "Something else", subject: "Trust Hub question" },
} as const;

export type Topic = keyof typeof TOPICS;

// A page, not mailto: links. Those do nothing on a computer without an e-mail app.
export const contactUrl = (about: Topic) => `/contact?about=${about}`;
