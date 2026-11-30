import { getDemoToken } from "@/lib/auth";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8002";

export type Paginated<T> = {
  items: T[];
  page: number;
  page_size: number;
  total: number;
  organization_id: string;
};

export type Contact = {
  id: string;
  organization_id: string;
  company_id: string | null;
  owner_user_id: string | null;
  first_name: string;
  last_name: string;
  email: string | null;
  phone: string | null;
  title: string | null;
  notes: string | null;
  archived: boolean;
};

export type Company = {
  id: string;
  name: string;
  domain: string | null;
  industry: string | null;
  phone: string | null;
  website: string | null;
  archived: boolean;
};

export type Lead = {
  id: string;
  title: string;
  status: string;
  company_id: string | null;
  contact_id: string | null;
  source_id: string | null;
  owner_user_id: string | null;
  notes: string | null;
  archived: boolean;
};

export type Deal = {
  id: string;
  name: string;
  pipeline_id: string;
  stage_id: string;
  amount: string;
  currency: string;
  probability: number;
  expected_close_date: string | null;
  won_reason: string | null;
  lost_reason: string | null;
  archived: boolean;
};

export type PipelineStage = {
  id: string;
  name: string;
  position: number;
  probability: number;
  is_won: boolean;
  is_lost: boolean;
};

export type Pipeline = {
  id: string;
  name: string;
  is_default: boolean;
  stages: PipelineStage[];
};

export type PipelineBoard = {
  pipeline: Pipeline;
  stages: {
    stage_id: string;
    stage_name: string;
    position: number;
    is_won: boolean;
    is_lost: boolean;
    deal_count: number;
    total_amount: string;
    deals: Deal[];
  }[];
  open_pipeline_value: string;
  won_total: string;
  lost_total: string;
};

export type Activity = {
  id: string;
  activity_type: string;
  subject: string;
  body: string | null;
  occurred_at: string;
  contact_id: string | null;
  deal_id: string | null;
  lead_id: string | null;
};

export type Task = {
  id: string;
  title: string;
  description: string | null;
  due_at: string | null;
  priority: string;
  status: string;
  completed_at: string | null;
};

async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const token = getDemoToken();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });
  if (res.status === 204) {
    if (!res.ok) {
      throw new Error(`Request failed (${res.status})`);
    }
    return undefined as T;
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(body?.error?.message ?? `Request failed (${res.status})`);
  }
  return body as T;
}

export async function apiHealth(): Promise<{ status: string }> {
  const res = await fetch(`${API_BASE}/health`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error("Health check failed");
  }
  return res.json();
}

export async function demoLogin(
  email: string,
  password: string,
): Promise<{ access_token: string; email: string; role: string }> {
  const res = await fetch(`${API_BASE}/api/v1/auth/demo-login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? "Login failed");
  }
  return res.json();
}

export function listContacts(params?: {
  search?: string;
  page_size?: number;
}) {
  const q = new URLSearchParams();
  if (params?.search) q.set("search", params.search);
  q.set("page_size", String(params?.page_size ?? 50));
  return apiFetch<Paginated<Contact>>(`/api/v1/contacts?${q}`);
}

export function createContact(payload: {
  first_name: string;
  last_name: string;
  email?: string;
  phone?: string;
  title?: string;
  company_id?: string;
  notes?: string;
}) {
  return apiFetch<Contact>("/api/v1/contacts", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listCompanies(params?: { search?: string; page_size?: number }) {
  const q = new URLSearchParams();
  if (params?.search) q.set("search", params.search);
  q.set("page_size", String(params?.page_size ?? 50));
  return apiFetch<Paginated<Company>>(`/api/v1/companies?${q}`);
}

export function createCompany(payload: {
  name: string;
  domain?: string;
  industry?: string;
  phone?: string;
}) {
  return apiFetch<Company>("/api/v1/companies", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listLeads(params?: {
  search?: string;
  status?: string;
  source_id?: string;
  owner_user_id?: string;
  page_size?: number;
}) {
  const q = new URLSearchParams();
  if (params?.search) q.set("search", params.search);
  if (params?.status) q.set("status", params.status);
  if (params?.source_id) q.set("source_id", params.source_id);
  if (params?.owner_user_id) q.set("owner_user_id", params.owner_user_id);
  q.set("page_size", String(params?.page_size ?? 50));
  return apiFetch<Paginated<Lead>>(`/api/v1/leads?${q}`);
}

export function createLead(payload: {
  title: string;
  status?: string;
  notes?: string;
  company_id?: string;
}) {
  return apiFetch<Lead>("/api/v1/leads", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listDeals(params?: {
  page_size?: number;
  search?: string;
  pipeline_id?: string;
  stage_id?: string;
  owner_user_id?: string;
}) {
  const q = new URLSearchParams();
  q.set("page_size", String(params?.page_size ?? 50));
  if (params?.search) q.set("search", params.search);
  if (params?.pipeline_id) q.set("pipeline_id", params.pipeline_id);
  if (params?.stage_id) q.set("stage_id", params.stage_id);
  if (params?.owner_user_id) q.set("owner_user_id", params.owner_user_id);
  return apiFetch<Paginated<Deal>>(`/api/v1/deals?${q}`);
}

export function createDeal(payload: {
  name: string;
  pipeline_id: string;
  stage_id: string;
  amount?: string;
  currency?: string;
}) {
  return apiFetch<Deal>("/api/v1/deals", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateDealStage(
  dealId: string,
  payload: {
    stage_id: string;
    confirm_won_lost?: boolean;
    won_reason?: string;
    lost_reason?: string;
  },
) {
  return apiFetch<Deal>(`/api/v1/deals/${dealId}/stage`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listPipelines() {
  return apiFetch<{ items: Pipeline[]; organization_id: string }>(
    "/api/v1/pipelines",
  );
}

export function getPipelineBoard(pipelineId: string) {
  return apiFetch<PipelineBoard>(`/api/v1/pipelines/${pipelineId}/board`);
}

export function listActivities(params: {
  contact_id?: string;
  deal_id?: string;
  lead_id?: string;
  chronological?: boolean;
}) {
  const q = new URLSearchParams();
  if (params.contact_id) q.set("contact_id", params.contact_id);
  if (params.deal_id) q.set("deal_id", params.deal_id);
  if (params.lead_id) q.set("lead_id", params.lead_id);
  q.set("chronological", String(params.chronological ?? true));
  q.set("page_size", "50");
  return apiFetch<Paginated<Activity>>(`/api/v1/activities?${q}`);
}

export function createActivity(payload: {
  activity_type: string;
  subject: string;
  body?: string;
  contact_id?: string;
  deal_id?: string;
  lead_id?: string;
}) {
  return apiFetch<Activity>("/api/v1/activities", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listTasks(params?: { status?: string; page_size?: number }) {
  const q = new URLSearchParams();
  if (params?.status) q.set("status", params.status);
  q.set("page_size", String(params?.page_size ?? 50));
  return apiFetch<Paginated<Task>>(`/api/v1/tasks?${q}`);
}

export function createTask(payload: {
  title: string;
  description?: string;
  priority?: string;
  due_at?: string;
  lead_id?: string | null;
  deal_id?: string | null;
  contact_id?: string | null;
}) {
  return apiFetch<Task>("/api/v1/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateTask(
  taskId: string,
  payload: { status?: string; priority?: string },
) {
  return apiFetch<Task>(`/api/v1/tasks/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export type AISource = {
  type: string;
  id: string;
  label: string;
};

export type AIResponse = {
  result: Record<string, unknown>;
  explanation: string;
  sources: AISource[];
  requires_confirmation: boolean;
};

export type NextActionItem = {
  id: string;
  kind: "overdue_task" | "stale_deal" | "lead_no_next_step" | string;
  title: string;
  priority: string;
  reason: string;
  suggested_action: string;
  lead_id?: string | null;
  deal_id?: string | null;
  task_id?: string | null;
  contact_id?: string | null;
  due_at?: string | null;
};

export function getLeadBrief(leadId: string) {
  return apiFetch<AIResponse>("/api/v1/ai/lead-brief", {
    method: "POST",
    body: JSON.stringify({
      input: { lead_id: leadId },
      context_ids: [leadId],
    }),
  });
}

export function getFollowUpDraft(
  leadId: string,
  objective: string,
  tone?: string,
) {
  return apiFetch<AIResponse>("/api/v1/ai/follow-up-draft", {
    method: "POST",
    body: JSON.stringify({
      input: { lead_id: leadId, objective, tone: tone ?? "professional" },
      context_ids: [leadId],
    }),
  });
}

export function getNextActions(options?: { stale_days?: number; limit?: number }) {
  return apiFetch<AIResponse>("/api/v1/ai/next-actions", {
    method: "POST",
    body: JSON.stringify({
      input: {},
      options: {
        stale_days: options?.stale_days ?? 14,
        limit: options?.limit ?? 50,
      },
    }),
  });
}

export type DuplicateGroup = {
  match_on: "email" | "phone" | string;
  match_value: string;
  contacts: Contact[];
};

export type DuplicateListResponse = {
  groups: DuplicateGroup[];
  organization_id: string;
};

export type ContactMergeResponse = {
  primary: Contact;
  secondary: Contact;
  reassigned: Record<string, number>;
  message: string;
};

export type CsvImportResult = {
  created: number;
  skipped: number;
  errors: string[];
  created_ids: string[];
};

export type StageConversionRow = {
  stage_id: string;
  stage_name: string;
  position: number;
  is_won: boolean;
  is_lost: boolean;
  deal_count: number;
  total_amount: string;
  share_of_pipeline: number;
};

export type PipelineByOwnerRow = {
  owner_user_id: string | null;
  owner_email: string | null;
  owner_name: string | null;
  open_deal_count: number;
  open_amount: string;
  won_deal_count: number;
  won_amount: string;
  lost_deal_count: number;
  lost_amount: string;
};

export type SourceConversionRow = {
  source_id: string | null;
  source_name: string;
  lead_count: number;
  by_status: Record<string, number>;
  converted_count: number;
  conversion_rate: number;
};

export type WonLostReasonRow = {
  outcome: string;
  reason_key: string;
  display_reason: string;
  deal_count: number;
  total_amount: string;
};

export type SalesReports = {
  organization_id: string;
  pipeline_id: string | null;
  pipeline_name: string | null;
  stage_conversion: StageConversionRow[];
  pipeline_by_owner: PipelineByOwnerRow[];
  source_conversion: SourceConversionRow[];
  won_lost_reasons: WonLostReasonRow[];
  open_pipeline_value: string;
  won_total: string;
  lost_total: string;
  lead_conversion_rate: number;
};

export type SavedView = {
  id: string;
  organization_id: string;
  owner_user_id: string;
  name: string;
  entity_type: "leads" | "deals" | "contacts" | "tasks" | string;
  filters: Record<string, unknown>;
  sort: string | null;
  is_default: boolean;
};

export function listContactDuplicates() {
  return apiFetch<DuplicateListResponse>("/api/v1/contacts/duplicates");
}

export function mergeContacts(payload: {
  primary_id: string;
  secondary_id: string;
  fill_empty_from_secondary?: boolean;
}) {
  return apiFetch<ContactMergeResponse>("/api/v1/contacts/merge", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function exportContactsCsv(): Promise<Blob> {
  return downloadCsv("/api/v1/contacts/export");
}

export async function exportLeadsCsv(): Promise<Blob> {
  return downloadCsv("/api/v1/leads/export");
}

export async function importContactsCsv(file: File): Promise<CsvImportResult> {
  return uploadCsv("/api/v1/contacts/import", file);
}

export async function importLeadsCsv(file: File): Promise<CsvImportResult> {
  return uploadCsv("/api/v1/leads/import", file);
}

export function getSalesReports(pipelineId?: string) {
  const q = new URLSearchParams();
  if (pipelineId) q.set("pipeline_id", pipelineId);
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<SalesReports>(`/api/v1/reports/sales${suffix}`);
}

export async function exportSalesReportCsv(
  slice: "stage" | "owner" | "source" | "won_lost",
  pipelineId?: string,
): Promise<Blob> {
  const q = new URLSearchParams();
  q.set("slice", slice);
  if (pipelineId) q.set("pipeline_id", pipelineId);
  return downloadCsv(`/api/v1/reports/sales/export.csv?${q}`);
}

export function listSavedViews(entityType?: string) {
  const q = new URLSearchParams();
  if (entityType) q.set("entity_type", entityType);
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<{ items: SavedView[]; organization_id: string }>(
    `/api/v1/saved-views${suffix}`,
  );
}

export function createSavedView(payload: {
  name: string;
  entity_type: string;
  filters: Record<string, unknown>;
  sort?: string | null;
  is_default?: boolean;
}) {
  return apiFetch<SavedView>("/api/v1/saved-views", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteSavedView(viewId: string) {
  return apiFetch<void>(`/api/v1/saved-views/${viewId}`, {
    method: "DELETE",
  });
}

export type AuditEvent = {
  id: string;
  organization_id: string;
  actor_user_id: string | null;
  entity_type: string;
  entity_id: string | null;
  action: string;
  summary: string;
  details_json: string | null;
  created_at: string;
};

export function listAuditEvents(params?: {
  entity_type?: string;
  entity_id?: string;
  action?: string;
  page?: number;
  page_size?: number;
}) {
  const q = new URLSearchParams();
  if (params?.entity_type) q.set("entity_type", params.entity_type);
  if (params?.entity_id) q.set("entity_id", params.entity_id);
  if (params?.action) q.set("action", params.action);
  if (params?.page) q.set("page", String(params.page));
  if (params?.page_size) q.set("page_size", String(params.page_size));
  const suffix = q.toString() ? `?${q}` : "";
  return apiFetch<Paginated<AuditEvent>>(`/api/v1/audit${suffix}`);
}

async function downloadCsv(path: string): Promise<Blob> {
  const token = getDemoToken();
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, {
    headers,
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? `Export failed (${res.status})`);
  }
  return res.blob();
}

async function uploadCsv(path: string, file: File): Promise<CsvImportResult> {
  const token = getDemoToken();
  const form = new FormData();
  form.append("file", file);
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers,
    body: form,
    cache: "no-store",
  });
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new Error(body?.error?.message ?? `Import failed (${res.status})`);
  }
  return body as CsvImportResult;
}

export function triggerBlobDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export { API_BASE };
