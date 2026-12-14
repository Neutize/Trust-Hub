import type { AddRuleRequest } from "./types/policy";

/** The fields of one typed list, such as "db:prod*, files/*". */
export function splitList(text: string): string[] {
  return [...new Set(text.split(/[,\n]/).map((s) => s.trim()).filter(Boolean))];
}

/**
 * Rules that let agents read a resource and refuse everything else on it.
 * The wider rule comes last: without it, a first rule would refuse all other work.
 */
export function readOnlyRules(resource: string, readAction: string): AddRuleRequest[] {
  return [
    { name: `read ${resource}`, subject: "*", action: readAction, resource, effect: "allow", priority: 300 },
    { name: `protect ${resource}`, subject: "*", action: "*", resource, effect: "deny", priority: 200 },
    ALLOW_THE_REST,
  ];
}

export const ALLOW_THE_REST: AddRuleRequest = {
  name: "allow everything else", subject: "*", action: "*", resource: "*", effect: "allow", priority: 0,
};
