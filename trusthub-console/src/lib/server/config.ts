import "server-only";

/**
 * Server settings, read when a request arrives. Names are looked up dynamically on
 * purpose: Next.js replaces a literal `process.env.NEXT_PUBLIC_*` at build time, and the
 * Docker build has no settings, which is how the console once shipped pointing at
 * localhost. Values are trimmed because a pasted key can carry a line break.
 */
function env(name: string): string {
  return (process.env[name] || "").trim();
}

const withoutSlash = (url: string) => url.replace(/\/+$/, "");

export const config = {
  gatewayUrl: () =>
    withoutSlash(env("GATEWAY_URL") || env("NEXT_PUBLIC_GATEWAY_URL") || "http://localhost:8700"),
  siteUrl: () => withoutSlash(env("NEXT_PUBLIC_SITE_URL") || "http://localhost:3000"),
  serviceToken: () => env("TRUSTHUB_SERVICE_TOKEN"),
  stripeSecretKey: () => env("STRIPE_SECRET_KEY"),
  stripeWebhookSecret: () => env("STRIPE_WEBHOOK_SECRET"),
  stripePricePro: () => env("STRIPE_PRICE_TRUSTHUB_PRO"),
  stripePriceEnterprise: () => env("STRIPE_PRICE_TRUSTHUB_ENTERPRISE"),
};
