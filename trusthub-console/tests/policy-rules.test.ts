import { describe, expect, it } from "vitest";
import { readOnlyRules, splitList } from "@/lib/policy-rules";

describe("policy rules", () => {
  it("reads a typed list", () => {
    expect(splitList(" db:prod*, files/* ,, db:prod*\npay")).toEqual(["db:prod*", "files/*", "pay"]);
    expect(splitList("  ")).toEqual([]);
  });

  it("puts reading above refusing, and everything else last", () => {
    const [read, refuse, rest] = readOnlyRules("db:prod*", "read");
    expect([read.effect, refuse.effect, rest.effect]).toEqual(["allow", "deny", "allow"]);
    expect(read.priority!).toBeGreaterThan(refuse.priority!);
    expect(refuse.priority!).toBeGreaterThan(rest.priority!);
  });
});
