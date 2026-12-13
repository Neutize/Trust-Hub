import path from "node:path";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "src"),
      // Next.js supplies this marker package at build time.
      "server-only": path.resolve(__dirname, "tests/server-only.ts"),
    },
  },
  test: { include: ["tests/**/*.test.ts"] },
});
