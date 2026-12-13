export const CONTACT_EMAIL = "smaan@ignite9.io";

const mailto = (subject: string) =>
  `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(subject)}`;

export const SALES_MAILTO = mailto("Trust Hub Enterprise");
export const SDK_MAILTO = mailto("Trust Hub SDK access");
export const SUPPORT_MAILTO = mailto("Trust Hub support");
