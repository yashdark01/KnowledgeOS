export interface User {
  user_id: string;
  email: string;
  full_name: string;
}

export interface Tenant {
  tenant_id: string;
  name: string;
  slug: string;
  status: string;
}

export interface Workspace {
  workspace_id: string;
  tenant_id: string;
  name: string;
  slug: string;
  description: string;
  category: string;
  status: string;
}

export interface WorkspaceMember {
  tenant_id: string;
  workspace_id: string;
  user_id: string;
  role: string;
  email?: string;
  full_name?: string;
}

export interface DocumentRecord {
  document_id: string;
  tenant_id: string;
  workspace_id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  checksum_sha256: string;
  object_key: string;
  status: string;
  error_message: string;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface Citation {
  document_id: string;
  snippet: string;
  score: number | null;
}

export type RetrievalMode = "hybrid" | "vector" | "graph";

export interface QueryRecord {
  query_id: string;
  tenant_id: string;
  workspace_id: string;
  user_id: string;
  question: string;
  mode: RetrievalMode;
  answer: string;
  citations: Citation[];
  evidence_count: number;
  insufficient_evidence: boolean;
  trace_id: string;
  created_at: string;
}

export interface WorkspaceAnalytics {
  workspace_id: string;
  tenant_id: string;
  total_documents: number;
  documents_by_status: Record<string, number>;
  total_queries: number;
  insufficient_evidence_queries: number;
  feedback_up: number;
  feedback_down: number;
}

export interface AuditEvent {
  event_id: string;
  tenant_id: string;
  workspace_id: string | null;
  actor_user_id: string;
  action: string;
  resource_type: string;
  resource_id: string;
  trace_id: string;
  created_at: string;
}

export interface DocumentVersion {
  version_id: string;
  document_id: string;
  tenant_id: string;
  workspace_id: string;
  version_number: number;
  object_key: string;
  checksum_sha256: string;
  size_bytes: number;
  status: string;
  created_at: string;
}

export interface WorkspaceKnowledgeConfig {
  workspace_id: string;
  tenant_id: string;
  default_retrieval_mode: RetrievalMode;
  llm_model_alias: string;
  embedding_model_alias: string;
  ocr_enabled: boolean;
  retention_days: number;
  updated_at: string;
}

export interface UsageSummary {
  tenant_id: string;
  total_operations: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_estimated_cost_usd: number;
  by_operation: Record<string, number>;
  avg_latency_ms: number;
}

export interface CrossWorkspaceCitation extends Citation {
  workspace_id: string;
  workspace_name: string;
}

export interface BulkUploadItemResult {
  filename: string;
  status: "created" | "failed";
  document_id: string | null;
  error: string | null;
}

export interface BulkUploadResponse {
  total: number;
  succeeded: number;
  failed: number;
  results: BulkUploadItemResult[];
}

export type ConnectorType = "s3_prefix" | "https_url";

export interface ExternalConnector {
  connector_id: string;
  tenant_id: string;
  workspace_id: string;
  name: string;
  connector_type: ConnectorType;
  config: Record<string, unknown>;
  status: "active" | "paused" | "error";
  last_synced_at: string | null;
  last_error: string;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface ConnectorSyncResult {
  connector_id: string;
  fetched: number;
  ingested: number;
  failed: number;
  errors: string[];
}
