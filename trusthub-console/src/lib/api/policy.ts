import { apiClient } from "../api-client";
import type {
  PolicyRule, Role, RoleBinding, PolicyTestRequest, PolicyTestResult,
  PolicyExport, AddRuleRequest, AddRoleRequest, AddBindingRequest,
} from "../types/policy";

export const policyApi = {
  listRules: () => apiClient.get<{ rules: PolicyRule[]; default_effect?: string }>("/console/policy/rules"),
  addRule: (rule: AddRuleRequest) => apiClient.post<{ status: string }>("/console/policy/rules", rule),
  deleteRule: (name: string) => apiClient.del<{ status: string }>(`/console/policy/rules/${encodeURIComponent(name)}`),

  listRoles: () => apiClient.get<{ roles: Role[] }>("/console/policy/roles"),
  addRole: (role: AddRoleRequest) => apiClient.post<{ status: string }>("/console/policy/roles", role),
  deleteRole: (name: string) => apiClient.del<{ status: string }>(`/console/policy/roles/${encodeURIComponent(name)}`),

  listBindings: () => apiClient.get<{ bindings: RoleBinding[] }>("/console/policy/bindings"),
  addBinding: (binding: AddBindingRequest) => apiClient.post<{ status: string }>("/console/policy/bindings", binding),
  deleteBinding: (binding: AddBindingRequest) => apiClient.del<{ status: string }>("/console/policy/bindings"),

  testPolicy: (req: PolicyTestRequest) => apiClient.post<PolicyTestResult>("/console/policy/test", req),
  exportPolicy: () => apiClient.get<PolicyExport>("/console/policy/export"),
};
