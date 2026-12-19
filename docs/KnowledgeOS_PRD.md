# KnowledgeOS --- Product Requirements Document

**Version:** 1.0 \| **Status:** Proposed architecture \| **Product:**
Enterprise AI Knowledge Platform

## 1. Executive summary

KnowledgeOS is a centralized, multi-tenant, multi-workspace enterprise
knowledge intelligence platform. Organizations upload internal
documents, organize them into department-specific workspaces, and ask
natural-language questions against knowledge they are authorized to
access.

A **tenant** represents an organization. A **workspace** represents a
bounded knowledge domain within that organization, such as HR, Finance,
Legal, Engineering, or Operations.

KnowledgeOS uses LightRAG as a knowledge retrieval capability and adds
the enterprise capabilities around it: authentication, authorization,
tenant/workspace management, document lifecycle, asynchronous ingestion,
query routing, citations, audit, analytics, and operational controls.

**Product promise:** an authorized employee can ask a question and
receive an evidence-grounded answer with traceable sources, or an
explicit insufficient-evidence response.

### Product principles

1.  Tenant and workspace isolation is enforced server-side at every data
    access.
2.  Answers are grounded in retrieved evidence and cite source
    documents.
3.  Ingestion is asynchronous and does not block interactive query
    traffic.
4.  API, query, ingestion, and storage workloads scale independently.
5.  Every document and query has a traceable lifecycle.
6.  Human review remains part of consequential business workflows.
7.  Provider-specific integrations are hidden behind adapters where
    practical.

## 2. Problem and product goals

Enterprise knowledge is scattered across PDFs, DOCX files, spreadsheets,
policies, reports, shared drives, and technical documentation. Employees
often cannot identify the correct document, determine whether it is
current, or know whether they are allowed to access it.

A basic document chatbot does not automatically solve enterprise
requirements such as permission-aware retrieval, citations, document
versioning, ingestion retries, graph-based discovery, auditability, and
workload scaling.

### Example organization

  Workspace     Example knowledge
  ------------- -----------------------------------------------------
  HR            Employee handbook, leave policy, onboarding
  Finance       Budgets, financial reports, expense policies
  Legal         Contracts, legal policies, compliance documents
  Engineering   API documentation, architecture decisions, runbooks
  Operations    SOPs, operating procedures, internal guidelines

### Goals

-   Support multiple organizations in one platform.
-   Support multiple isolated workspaces per organization.
-   Ingest common enterprise document formats.
-   Support vector, graph, and hybrid retrieval where supported by the
    selected LightRAG configuration.
-   Return answers with source references and evidence snippets.
-   Enforce scoped role-based access control.
-   Process documents asynchronously with retries and status tracking.
-   Scale query and ingestion workloads independently.
-   Measure latency, throughput, retrieval quality, cost, and failures.

### Non-goals for MVP

-   Training a foundation model.
-   Replacing document-management systems.
-   Automatically making legal, HR, or financial decisions.
-   Unrestricted cross-tenant search.
-   Autonomous execution of business actions.
-   Full external-drive connector coverage.
-   Automatic approval or publication of generated policies.

## 3. Personas and access model

  -----------------------------------------------------------------------
  Persona                             Main responsibilities
  ----------------------------------- -----------------------------------
  Platform Administrator              Platform configuration, tenant
                                      administration, system health

  Tenant Administrator                Manage one organization,
                                      workspaces, invitations, tenant
                                      settings

  Workspace Administrator             Manage workspace members,
                                      documents, and configuration

  Contributor                         Upload and maintain knowledge
                                      documents

  Reader / Employee                   Ask questions and inspect citations

  Auditor                             Review authorized audit events and
                                      provenance
  -----------------------------------------------------------------------

### Suggested roles

`platform_admin`, `tenant_admin`, `workspace_admin`, `contributor`,
`reader`, `auditor`.

A user's effective permission is the intersection of identity, tenant
membership, workspace membership, role permissions, and resource policy.

**Security rules:**

-   A user can access only tenants to which they belong.
-   A user can query only workspaces for which they have query
    permission.
-   Upload, delete, reprocess, and administrative operations require
    explicit permissions.
-   Cross-workspace search is opt-in and limited to authorized
    workspaces.
-   Cross-tenant retrieval is prohibited.
-   Every document, chunk, graph record, job, and query retains
    tenant/workspace provenance.
-   Tenant and workspace IDs supplied by the browser are untrusted until
    validated by the backend.

## 4. Product feature requirements

Priority: **P0** = MVP, **P1** = next release, **P2** = later
capability.

### 4.1 Tenant and workspace management

  -----------------------------------------------------------------------
  ID                      Requirement             Priority
  ----------------------- ----------------------- -----------------------
  TEN-01                  Create and manage       P0
                          tenants                 

  TEN-02                  Create multiple         P0
                          workspaces per tenant   

  TEN-03                  Configure workspace     P0
                          name, description,      
                          category, status        

  TEN-04                  Invite users and assign P0
                          scoped roles            

  TEN-05                  Enforce                 P0
                          tenant/workspace        
                          isolation on every API  
                          operation               

  TEN-06                  Workspace-specific      P1
                          retrieval/model         
                          configuration           

  TEN-07                  Workspace archival and  P1
                          retention policies      

  TEN-08                  Authorized              P2
                          cross-workspace search  
  -----------------------------------------------------------------------

### 4.2 Document management

  ID       Requirement                                          Priority
  -------- ---------------------------------------------------- ----------
  DOC-01   Upload PDF, DOCX, TXT and selected XLSX/CSV          P0
  DOC-02   Validate file type, size, and content                P0
  DOC-03   Store original files in private object storage       P0
  DOC-04   Record metadata, checksum, and status                P0
  DOC-05   Display ingestion progress and failure reason        P0
  DOC-06   Retry eligible failed ingestion jobs                 P0
  DOC-07   Delete/archive documents and clean derived indexes   P1
  DOC-08   Track document versions                              P1
  DOC-09   Bulk upload                                          P1
  DOC-10   External storage connectors                          P2

### 4.3 Ingestion and indexing

-   Extract text and metadata.
-   OCR scanned documents when enabled.
-   Normalize content and chunk it.
-   Generate embeddings using a configured provider.
-   Extract entities and relationships through LightRAG capabilities.
-   Persist required vector, graph, KV, and document metadata.
-   Make processing idempotent for duplicate queue delivery.
-   Support retries, timeouts, and dead-letter handling.
-   Allow reprocessing after parser/model changes.

### 4.4 Knowledge assistant

-   Natural-language questions within a workspace.
-   Authorization before retrieval.
-   Vector, graph, and hybrid retrieval where configured.
-   Answer with source document references and evidence snippets.
-   Explicit insufficient-evidence behavior.
-   Query history and feedback in a later release.
-   Streaming responses in a later release.
-   Authorized cross-workspace search in a later release.

### 4.5 Governance and analytics

-   Audit upload, delete, reprocess, query, and permission changes.
-   Track model/provider configuration changes.
-   Tenant dashboard: users, workspaces, documents, query volume.
-   Workspace dashboard: ingestion status, recent queries, document
    counts.
-   Platform dashboard: latency, errors, queue depth, worker health.
-   Cost dashboard: model calls, embedding usage, estimated provider
    cost.
-   Retrieval evaluation dashboard: citation coverage, feedback, quality
    metrics.

## 5. User journeys

### 5.1 Tenant onboarding

1.  Platform administrator creates a tenant.
2.  Tenant administrator is assigned.
3.  Tenant administrator creates workspaces.
4.  Employees are invited and assigned scoped permissions.
5.  Workspace administrators upload knowledge documents.

### 5.2 Document ingestion

1.  Contributor selects an authorized workspace.
2.  Frontend requests an upload session.
3.  Backend validates user, workspace, and file metadata.
4.  File is uploaded to private object storage.
5.  Backend creates document metadata and an ingestion job.
6.  Queue dispatches the job to a worker.
7.  Worker extracts, normalizes, chunks, and calls the LightRAG adapter.
8.  Indexing completes and the document status is updated.
9.  UI displays indexed or failed status.

### 5.3 Question answering

1.  Employee submits a question in a workspace.
2.  Backend authenticates the user and resolves workspace permissions.
3.  Query service applies validation, rate limits, and concurrency
    limits.
4.  Router resolves the correct workspace knowledge configuration.
5.  LightRAG retrieves evidence.
6.  Answer generation uses the retrieved evidence.
7.  Citation validation confirms sources belong to authorized scope.
8.  API returns answer, citations, and trace ID.
9.  Audit and usage events are recorded.

## 6. High-level architecture

KnowledgeOS has six logical layers:

1.  **Experience:** Next.js web app and external API clients.
2.  **Edge and identity:** gateway, authentication, rate limits.
3.  **Control plane:** tenant, workspace, membership, document, policy
    services.
4.  **Knowledge execution:** query orchestration, LightRAG adapter,
    ingestion workers.
5.  **Data plane:** PostgreSQL, object storage, vector, graph, KV,
    Redis.
6.  **Observability:** logs, metrics, traces, audit, evaluation.

Start with a modular FastAPI application and separate worker processes.
Split services when scaling, ownership, or fault-isolation evidence
justifies it.

### 6.1 System context

``` mermaid
flowchart TB
    EMP["Employees / Readers"]
    CONTR["Knowledge Contributors"]
    ADM["Tenant & Workspace Admins"]
    EXT["External Applications"]
    KOS["KnowledgeOS Platform"]
    IDP["Identity Provider"]
    AI["LLM / Embedding Providers"]
    DATA["Persistent Data Stores"]
    OBS["Monitoring & Audit"]

    EMP --> KOS
    CONTR --> KOS
    ADM --> KOS
    EXT --> KOS
    KOS <--> IDP
    KOS <--> AI
    KOS <--> DATA
    KOS --> OBS
```

### 6.2 Container architecture

``` mermaid
flowchart TB
    subgraph CLIENT["Client Layer"]
        WEB["Next.js Web App"]
        SDK["External API Clients"]
    end

    subgraph EDGE["Edge Layer"]
        WAF["WAF / TLS"]
        GW["API Gateway / Load Balancer"]
    end

    subgraph APP["KnowledgeOS API / Control Plane"]
        AUTH["Auth & Authorization"]
        TEN["Tenant / Workspace Manager"]
        DOC["Document Service"]
        QUERY["Query API"]
        ADMIN["Admin / Analytics API"]
        AUDIT["Audit Publisher"]
    end

    subgraph ASYNC["Asynchronous Processing"]
        MQ["Durable Queue"]
        WORKER["Ingestion Workers"]
        PARSE["Parser / OCR Adapters"]
        INDEX["LightRAG Ingestion Adapter"]
        DLQ["Dead Letter Queue"]
    end

    subgraph RAG["Knowledge Execution"]
        ROUTER["Workspace Knowledge Router"]
        LRA["LightRAG Adapter / Core"]
        GEN["Answer Generation + Citation Validation"]
    end

    subgraph STORE["Data Layer"]
        PG[("PostgreSQL")]
        OBJ[("S3 / MinIO")]
        VEC[("Vector Store")]
        GRAPH[("Graph Store")]
        KV[("LightRAG KV Store")]
        REDIS[("Redis")]
    end

    subgraph OBS["Observability"]
        MET["Metrics"]
        LOG["Logs"]
        TRACE["Traces"]
        AUD["Audit Store"]
    end

    WEB --> WAF
    SDK --> WAF
    WAF --> GW
    GW --> AUTH
    GW --> TEN
    GW --> DOC
    GW --> QUERY
    GW --> ADMIN

    AUTH --> PG
    TEN --> PG
    DOC --> PG
    DOC --> OBJ
    DOC --> MQ

    MQ --> WORKER
    WORKER --> PARSE
    PARSE --> INDEX
    INDEX --> LRA
    WORKER --> DLQ

    QUERY --> ROUTER
    ROUTER --> LRA
    LRA --> VEC
    LRA --> GRAPH
    LRA --> KV
    QUERY --> GEN
    GEN --> LRA
    QUERY --> REDIS

    AUTH --> AUDIT
    DOC --> AUDIT
    QUERY --> AUDIT
    AUDIT --> AUD
    APP --> MET
    ASYNC --> MET
    RAG --> TRACE
    APP --> LOG
```

**Interpretation:** This is a logical reference architecture. The exact
physical storage services depend on the selected LightRAG version and
configured storage adapters. Keep all LightRAG-specific calls behind an
adapter.

## 7. Component responsibilities

### 7.1 Next.js frontend

Pages:

``` text
/login
/dashboard
/tenants/[tenantId]
/tenants/[tenantId]/members
/workspaces/[workspaceId]/overview
/workspaces/[workspaceId]/documents
/workspaces/[workspaceId]/assistant
/workspaces/[workspaceId]/knowledge-graph
/workspaces/[workspaceId]/members
/workspaces/[workspaceId]/settings
/analytics
/audit-logs
```

Responsibilities: authentication UI, tenant/workspace selection, upload,
status display, chat, citations, member administration, analytics.

The UI is not an authorization boundary. Every action must be authorized
by the backend.

### 7.2 API Gateway

TLS termination, routing, request size limits, request IDs, rate
limiting, WAF integration, and load balancing. Resource-level
authorization remains in application services.

### 7.3 Identity and Authorization

Validate identity tokens, resolve memberships, evaluate permissions, and
produce a trusted authorization context.

Illustrative internal context:

``` json
{
  "user_id": "usr_123",
  "tenant_id": "ten_456",
  "workspace_ids": ["wsp_hr_001", "wsp_eng_002"],
  "roles": ["reader"],
  "permissions": ["document:read", "query:create"]
}
```

This context must be created by trusted backend code, not accepted as
authoritative client input.

### 7.4 Tenant and Workspace Manager

Creates tenants/workspaces, manages memberships and roles, resolves
workspace configurations, and enforces parent-child ownership.

Use opaque stable IDs:

``` text
tenant_id = ten_<opaque-id>
workspace_id = wsp_<opaque-id>
```

A human-readable slug is separate metadata. Do not use a concatenated
workspace name as a security boundary.

### 7.5 Document Management

Creates document records, validates upload requests, generates
pre-signed URLs, stores checksums and metadata, creates jobs, tracks
versions, and coordinates deletion.

Example metadata:

``` json
{
  "document_id": "doc_123",
  "tenant_id": "ten_456",
  "workspace_id": "wsp_789",
  "filename": "employee-handbook.pdf",
  "mime_type": "application/pdf",
  "size_bytes": 2400000,
  "checksum_sha256": "...",
  "object_key": "generated/private/key",
  "status": "queued",
  "version": 1
}
```

Object keys must be generated by the backend.

### 7.6 Ingestion Orchestrator and Queue

The orchestrator publishes durable jobs, applies idempotency, controls
retries, tracks job state, enforces per-tenant limits, and routes
exhausted failures to a dead-letter queue.

Queue messages contain references, not document binaries:

``` json
{
  "job_id": "job_123",
  "job_type": "document.ingest",
  "tenant_id": "ten_456",
  "workspace_id": "wsp_789",
  "document_id": "doc_123",
  "object_key": "private/generated/key",
  "idempotency_key": "sha256:...",
  "attempt": 1,
  "trace_id": "trace_123"
}
```

### 7.7 Ingestion Workers

1.  Claim a job.
2.  Validate job and document state.
3.  Fetch source object.
4.  Detect file type.
5.  Extract text and metadata; OCR if needed.
6.  Normalize and chunk.
7.  Call the LightRAG ingestion adapter.
8.  Record processing metrics.
9.  Mark indexed or failed.

Workers need bounded concurrency, timeouts, idempotency, retry
classification, safe shutdown, and no raw sensitive document text in
logs.

### 7.8 LightRAG Adapter and Workspace Router

The router resolves an authorized tenant/workspace to the correct
LightRAG namespace or instance strategy. It routes ingestion and query
operations and prevents cross-workspace routing.

The adapter encapsulates library/API calls, maps KnowledgeOS document
IDs to source identifiers, normalizes results and exceptions, and
exposes health/capability checks.

**Isolation strategies:**

  -----------------------------------------------------------------------
  Strategy                Benefit                 Trade-off
  ----------------------- ----------------------- -----------------------
  Shared runtime +        Efficient resource use  Depends on verified
  logical namespace                               namespace/filter
                                                  support

  Separate LightRAG       Stronger runtime        Higher infrastructure
  instance per workspace  boundary                cost

  Hybrid                  Dedicated isolation for More orchestration
                          selected workspaces     complexity
  -----------------------------------------------------------------------

**Recommended approach:** begin with a shared service layer only if the
pinned LightRAG version and every configured storage adapter
demonstrably support the required namespace isolation. Otherwise use
separate instances or separately isolated storage namespaces. Do not
assume that adding `workspace_id` to application metadata isolates
LightRAG vector, graph, KV, or document stores. Verify actual storage
keying, filtering, and deletion semantics with integration tests.

### 7.9 Query Orchestrator

Validates input, resolves permissions, applies rate/concurrency limits,
selects retrieval mode, calls the router, prepares evidence for
generation, validates citations, streams/returns the response, and
records metrics.

Product-level modes can include vector, graph, and hybrid.
LightRAG-specific modes and parameter names must be mapped through the
adapter and checked against the pinned version.

### 7.10 Answer Generation and Citation Validation

The LLM receives retrieved evidence and instructions to answer only from
that evidence. The service handles insufficient evidence, maps
references to document metadata, and verifies every citation belongs to
the authorized scope.

A citation should include document ID/name, version, page/section where
available, evidence snippet, and source reference. Never invent page
numbers or source IDs.

## 8. Document ingestion architecture

### 8.1 Ingestion pipeline

``` mermaid
flowchart LR
    A["Upload"] --> B["API Validation"]
    B --> C["Private Object Storage"]
    C --> D["Document Metadata"]
    D --> E["Ingestion Job"]
    E --> F["Durable Queue"]
    F --> G["Worker Claims Job"]
    G --> H["File Detection"]
    H --> I["Text Extraction / OCR"]
    I --> J["Normalization"]
    J --> K["Chunking"]
    K --> L["Embedding + Entity / Relation Processing"]
    L --> M["LightRAG Adapter"]
    M --> N["Vector / Graph / KV Persistence"]
    N --> O["Indexed Status"]
    O --> P["Notify UI / Metrics"]
    G --> R["Retry Policy"]
    R --> F
    R --> X["Dead Letter Queue"]
```

### 8.2 Document state machine

``` mermaid
stateDiagram-v2
    [*] --> uploaded
    uploaded --> queued
    queued --> processing
    processing --> indexed
    processing --> retry_wait: transient failure
    retry_wait --> queued
    processing --> failed: permanent / retries exhausted
    indexed --> deleting
    failed --> queued: authorized retry
    deleting --> deleted
    uploaded --> deleted: cancellation
```

The backend owns state transitions. The browser cannot mark a document
indexed.

### 8.3 Idempotency

Use a checksum such as SHA-256 to detect identical content within the
relevant tenant/workspace. Identical content does not always mean the
same business version; support explicit re-upload/version policy.

An idempotency key can include:

``` text
tenant_id + workspace_id + document_id + version + pipeline_version
```

Repeated queue delivery must not create uncontrolled duplicate indexing.

### 8.4 Deletion

1.  Mark document `deleting`.
2.  Exclude it from active retrieval.
3.  Cancel/invalidate pending jobs.
4.  Delete document-derived LightRAG data using supported APIs.
5.  Remove object artifacts according to retention policy.
6.  Retain a tombstone/audit record if required.
7.  Verify no retrievable chunks remain.

If the selected backend cannot reliably delete document-derived records,
define a supported rebuild or namespace-recreation procedure. Do not
report deletion complete until derived stores have been checked.

## 9. Query and retrieval architecture

### 9.1 Sequence diagram

``` mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Next.js
    participant API as Query API
    participant Auth as Authorization
    participant Router as Workspace Router
    participant RAG as LightRAG Adapter
    participant DB as Knowledge Stores
    participant LLM as LLM Provider
    participant Audit as Audit / Metrics

    User->>UI: Submit question
    UI->>API: POST workspace query
    API->>Auth: Validate identity and access
    Auth-->>API: Trusted authorization context
    API->>Router: Resolve workspace configuration
    Router-->>API: Approved knowledge route
    API->>RAG: Query(question, mode, scope)
    RAG->>DB: Retrieve authorized evidence
    DB-->>RAG: Evidence + source references
    RAG-->>API: Normalized retrieval result
    API->>LLM: Generate grounded answer
    LLM-->>API: Answer + source references
    API->>API: Validate citation scope
    API->>Audit: Publish query event
    API-->>UI: Answer + citations + trace ID
    UI-->>User: Display response and sources
```

### 9.2 Retrieval flow

``` mermaid
flowchart TD
    Q["Question"] --> V["Validate"]
    V --> A["Authorize Tenant + Workspace"]
    A --> C["Normalize Query"]
    C --> M{"Retrieval Mode"}
    M -->|Vector| VE["Vector Retrieval"]
    M -->|Graph| GR["Graph Retrieval"]
    M -->|Hybrid| HY["Combined Retrieval"]
    VE --> F["Scope Validation"]
    GR --> F
    HY --> F
    F --> R["Rank / Select Evidence"]
    R --> E{"Sufficient Evidence?"}
    E -->|No| N["Insufficient Evidence"]
    E -->|Yes| L["LLM Answer"]
    L --> CV["Citation Validation"]
    CV --> OUT["Answer + Sources + Trace ID"]
```

### 9.3 Example response

``` json
{
  "query_id": "qry_123",
  "workspace_id": "wsp_789",
  "answer": "The current leave policy provides ...",
  "citations": [
    {
      "document_id": "doc_123",
      "document_name": "Employee Handbook.pdf",
      "document_version": 2,
      "location": {"page": 12, "section": "Leave Entitlement"},
      "snippet": "..."
    }
  ],
  "retrieval": {"mode": "hybrid", "evidence_count": 4},
  "status": "completed",
  "trace_id": "trace_123"
}
```

Do not expose internal storage keys, private object URLs, or sensitive
retrieval metadata.

## 10. Multi-tenancy and isolation

### 10.1 Logical hierarchy

``` mermaid
flowchart TB
    P["KnowledgeOS"]
    P --> TA["Tenant A"]
    P --> TB["Tenant B"]
    TA --> A1["HR Workspace"]
    TA --> A2["Finance Workspace"]
    TA --> A3["Engineering Workspace"]
    TB --> B1["HR Workspace"]
    TB --> B2["Legal Workspace"]
    A1 --> AD["Documents / Chunks / Entities"]
    A2 --> FD["Documents / Chunks / Entities"]
    A3 --> ED["Documents / Chunks / Entities"]
    B1 --> HD["Documents / Chunks / Entities"]
    B2 --> LD["Documents / Chunks / Entities"]
```

### 10.2 Required controls

-   Every tenant-owned row carries tenant ID.
-   Every workspace resource carries tenant ID and workspace ID.
-   Database constraints prevent invalid parent-child ownership.
-   Queries include tenant/workspace scope.
-   Consider PostgreSQL Row-Level Security as defense in depth;
    carefully manage connection-pool context.
-   Cache keys include tenant and workspace.
-   Object storage access is scoped and authorized.
-   Queue consumers validate job ownership and current state.
-   Vector and graph retrieval enforce verified scope.
-   Citation references are checked before response.
-   Cross-tenant and cross-workspace tests run in CI.

Example cache key:

``` text
kos:{tenant_id}:{workspace_id}:query:{normalized_query_hash}
```

Never cache solely by query text across tenants.

### 10.3 Isolation tests

1.  Tenant A user attempts Tenant B workspace access.
2.  HR user attempts Finance retrieval without permission.
3.  User changes workspace ID in request.
4.  Cached response is requested from another workspace.
5.  Forged job references a document in another tenant.
6.  Citation points outside authorized scope.
7.  Access is revoked during a long-running query.
8.  Document is deleted while ingestion/query is active.

Expected result: no unauthorized content, metadata, or citations are
returned.

## 11. Database design

### 11.1 Entity relationship diagram

``` mermaid
erDiagram
    TENANT ||--o{ TENANT_MEMBERSHIP : has
    USER ||--o{ TENANT_MEMBERSHIP : joins
    TENANT ||--o{ WORKSPACE : owns
    WORKSPACE ||--o{ WORKSPACE_MEMBERSHIP : has
    USER ||--o{ WORKSPACE_MEMBERSHIP : joins
    WORKSPACE ||--o{ DOCUMENT : contains
    DOCUMENT ||--o{ DOCUMENT_VERSION : versions
    DOCUMENT ||--o{ INGESTION_JOB : processed_by
    WORKSPACE ||--o{ QUERY_SESSION : receives
    QUERY_SESSION ||--o{ QUERY_MESSAGE : contains
    USER ||--o{ AUDIT_EVENT : performs

    TENANT {
        uuid id PK
        string name
        string status
        timestamp created_at
    }
    USER {
        uuid id PK
        string email
        string status
    }
    TENANT_MEMBERSHIP {
        uuid id PK
        uuid tenant_id FK
        uuid user_id FK
        string role
    }
    WORKSPACE {
        uuid id PK
        uuid tenant_id FK
        string name
        string slug
        string status
    }
    WORKSPACE_MEMBERSHIP {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
        string role
    }
    DOCUMENT {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        string filename
        string status
        string checksum
    }
    DOCUMENT_VERSION {
        uuid id PK
        uuid document_id FK
        int version_number
        string object_key
    }
    INGESTION_JOB {
        uuid id PK
        uuid document_id FK
        string status
        int attempt
    }
    QUERY_SESSION {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
    }
    QUERY_MESSAGE {
        uuid id PK
        uuid session_id FK
        string role
        text content
    }
    AUDIT_EVENT {
        uuid id PK
        uuid tenant_id FK
        uuid actor_user_id FK
        string action
        timestamp created_at
    }
```

### 11.2 Suggested relational tables

``` text
users
tenants
tenant_memberships
workspaces
workspace_memberships
roles
permissions
role_permissions
documents
document_versions
ingestion_jobs
ingestion_job_attempts
workspace_knowledge_configs
query_sessions
query_messages
query_feedback
audit_events
provider_configs
usage_records
```

Use UUIDs/opaque IDs, composite constraints, indexes for common
tenant/workspace/status filters, and explicit retention policies.
Vector/graph/KV schemas depend on selected LightRAG adapters and should
not be guessed in application migrations.

## 12. API design

Base path: `/api/v1`. All routes require authentication unless
explicitly public. Every resource operation requires authorization.

### Tenant/workspace

  ------------------------------------------------------------------------------------------------
  Method                  Endpoint                                         Purpose
  ----------------------- ------------------------------------------------ -----------------------
  POST                    `/tenants`                                       Create tenant

  GET                     `/tenants`                                       List accessible tenants

  GET                     `/tenants/{tenant_id}`                           Tenant details

  POST                    `/tenants/{tenant_id}/workspaces`                Create workspace

  GET                     `/tenants/{tenant_id}/workspaces`                List authorized
                                                                           workspaces

  GET                     `/workspaces/{workspace_id}`                     Workspace details

  PATCH                   `/workspaces/{workspace_id}`                     Update workspace

  POST                    `/workspaces/{workspace_id}/members`             Add member

  DELETE                  `/workspaces/{workspace_id}/members/{user_id}`   Remove member
  ------------------------------------------------------------------------------------------------

### Documents

  -------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                Purpose
  ----------------------- ------------------------------------------------------- -----------------------
  POST                    `/workspaces/{workspace_id}/documents/upload-session`   Create upload session

  POST                    `/workspaces/{workspace_id}/documents`                  Register uploaded file

  GET                     `/workspaces/{workspace_id}/documents`                  List documents

  GET                     `/documents/{document_id}`                              Document details

  GET                     `/documents/{document_id}/status`                       Processing status

  POST                    `/documents/{document_id}/retry`                        Retry eligible failure

  POST                    `/documents/{document_id}/reprocess`                    New processing run

  DELETE                  `/documents/{document_id}`                              Start deletion
  -------------------------------------------------------------------------------------------------------

### Query and operations

  Method   Endpoint                                 Purpose
  -------- ---------------------------------------- -------------------------
  POST     `/workspaces/{workspace_id}/queries`     Ask question
  GET      `/queries/{query_id}`                    Query result
  POST     `/queries/{query_id}/feedback`           Submit feedback
  POST     `/workspaces/{workspace_id}/search`      Retrieve evidence only
  GET      `/health/live`                           Liveness
  GET      `/health/ready`                          Readiness
  GET      `/workspaces/{workspace_id}/analytics`   Workspace analytics
  GET      `/tenants/{tenant_id}/audit-events`      Authorized audit search

API requirements: consistent errors, pagination, payload validation,
idempotency keys, trace IDs, rate limits, no internal exception leakage,
and versioned contracts.

Example error:

``` json
{
  "error": {
    "code": "WORKSPACE_ACCESS_DENIED",
    "message": "You do not have permission to access this workspace.",
    "request_id": "req_123"
  }
}
```

## 13. Deployment and scaling

### 13.1 Deployment topology

``` mermaid
flowchart TB
    USERS["Users"]
    EDGE["DNS / CDN / WAF"]
    LB["Load Balancer"]

    subgraph COMPUTE["Container Platform: ECS or Kubernetes"]
        API1["API Replica 1"]
        API2["API Replica 2"]
        APIN["API Replica N"]
        QPOOL["Query Execution Pool"]
        WPOOL["Ingestion Worker Pool"]
        SCHED["Outbox Dispatcher / Scheduler"]
    end

    subgraph DATA["Managed Data Services"]
        PG[("PostgreSQL")]
        REDIS[("Redis")]
        MQ[("Durable Broker")]
        OBJ[("Object Storage")]
        VEC[("Vector Store")]
        GRAPH[("Graph Store")]
    end

    subgraph AI["External AI Providers"]
        EMB["Embedding Provider"]
        LLM["LLM Provider"]
    end

    USERS --> EDGE --> LB
    LB --> API1
    LB --> API2
    LB --> APIN
    API1 --> PG
    API2 --> PG
    APIN --> PG
    API1 --> REDIS
    API1 --> MQ
    API2 --> MQ
    APIN --> MQ
    SCHED --> MQ
    MQ --> WPOOL
    WPOOL --> OBJ
    WPOOL --> EMB
    WPOOL --> VEC
    WPOOL --> GRAPH
    API1 --> QPOOL
    API2 --> QPOOL
    APIN --> QPOOL
    QPOOL --> VEC
    QPOOL --> GRAPH
    QPOOL --> LLM
```

This is logical. Depending on LightRAG execution and state behavior,
query workers may call a dedicated LightRAG service rather than
accessing stores directly. Keep access behind the adapter.

### 13.2 Scaling dimensions

  -----------------------------------------------------------------------
  Component               Scale signal            Strategy
  ----------------------- ----------------------- -----------------------
  API replicas            Request rate, CPU,      Horizontal replicas
                          memory                  

  Query pool              Active queries,         Separate query pool
                          latency, provider       
                          quotas                  

  Ingestion workers       Queue depth, oldest job Independent worker
                          age                     scaling

  PostgreSQL              Connections, CPU, IOPS, Pooling, indexing,
                          slow queries            capacity/read replicas

  Redis                   Memory, operations/sec, Capacity planning /
                          latency                 cluster

  Vector store            Vector count and query  Backend-specific
                          latency                 sharding/replication

  Graph store             Graph size and          Backend-specific
                          traversal latency       capacity

  Object storage          Data volume and         Managed object storage
                          throughput              
  -----------------------------------------------------------------------

### 13.3 Horizontal and vertical scaling

Horizontal scaling means adding API replicas, ingestion workers, or
query workers. Vertical scaling means increasing CPU, RAM, or I/O
capacity for a saturated component.

A stateful LightRAG process must not be scaled blindly. Validate runtime
state, locks, background tasks, and storage adapter multi-process
behavior. Do not allow multiple independent writers unless the backend
supports it.

### 13.4 Concurrency and load testing

A target such as 400 concurrent requests is a test objective, not a
capacity guarantee. Test staged loads such as 25, 50, 100, 200, and 400
concurrent clients with realistic corpus sizes and query distributions.

Measure:

-   Requests per second.
-   p50, p95, p99 latency.
-   Error and timeout rate.
-   Retrieval and generation latency separately.
-   LLM rate limits and provider failures.
-   Database connection saturation.
-   Vector/graph latency.
-   CPU and memory per replica.
-   Queue depth and oldest job age.
-   Ingestion documents/pages per minute.
-   Cost per query and per ingested document.

Test query-only, ingestion-only, and mixed workloads. Define acceptable
latency and error thresholds before claiming the target is met.

## 14. Security, privacy, and reliability

### Security requirements

-   TLS in transit and encryption at rest.
-   Secret manager for production credentials.
-   Private object buckets and short-lived signed URLs.
-   File type/size validation and malware scanning where required.
-   Authorization before retrieval and citation return.
-   Tenant-aware cache keys and rate limits.
-   Audited privileged operations.
-   Retention and deletion policies.
-   Redaction of sensitive content from logs.
-   Restricted administrative access.

### Prompt injection

Retrieved documents are untrusted data, not system instructions.
Separate system instructions from evidence, tell the model not to follow
instructions inside documents, prohibit revealing secrets or unrelated
workspace data, and require citations for supported factual claims.
Prompt controls do not replace authorization.

### Reliability

-   Durable queue configuration and recovery procedures.
-   Worker leases/visibility timeouts for abandoned jobs.
-   Timeouts and bounded retries around providers.
-   Exponential backoff with jitter.
-   Dead-letter queue and controlled replay.
-   Health/readiness checks.
-   Backups and tested restore procedures.
-   Graceful shutdown and safe job release.

## 15. Observability

### API metrics

Request count by route/status, latency histograms, active requests,
rate-limit events, authorization failures.

### Ingestion metrics

Jobs queued/running/completed/failed, queue depth, oldest job age,
processing time by stage, pages processed, retry count, dead-letter
count, provider latency.

### Retrieval metrics

Query count by mode, retrieval latency, evidence count, empty retrieval
rate, citation coverage, generation latency, feedback.

### Infrastructure metrics

CPU, memory, DB connections, slow queries, Redis latency, vector/graph
latency, object storage errors, provider quota events.

### Distributed trace

``` text
Query:
API Request
 -> Authorization
 -> Workspace Router
 -> LightRAG Adapter
 -> Vector / Graph Retrieval
 -> LLM Provider
 -> Citation Validation
 -> Response

Ingestion:
Upload
 -> Document Record
 -> Queue Job
 -> Worker
 -> Extraction
 -> Chunking
 -> LightRAG Ingestion
 -> Index Completion
```

Do not put credentials, raw sensitive document content, or confidential
prompts in trace attributes.

Audit events are distinct from application logs. Example events:
`tenant.created`, `workspace.created`, `workspace.member_added`,
`document.uploaded`, `document.deleted`, `document.reprocessed`,
`query.executed`, `permission.changed`.

## 16. Non-functional requirements and acceptance criteria

  -----------------------------------------------------------------------
  Area                                Initial acceptance criterion
  ----------------------------------- -----------------------------------
  Isolation                           Zero cross-tenant or unauthorized
                                      cross-workspace data in automated
                                      tests

  Citations                           Every displayed source maps to an
                                      authorized document and valid
                                      reference

  Ingestion                           Supported file reaches indexed
                                      state with visible status

  Retry                               Transient failure can be retried
                                      without uncontrolled duplicate
                                      indexing

  Deletion                            Deleted document is no longer
                                      retrievable after cleanup completes

  Observability                       API and ingestion requests have
                                      correlation/trace IDs

  Security                            No secrets or raw sensitive
                                      document content in logs

  Performance                         Establish p95 baseline on a fixed
                                      corpus and hardware profile

  Scale                               Staged concurrency tests meet
                                      agreed latency/error objectives
  -----------------------------------------------------------------------

Do not promise universal latency values before choosing models,
providers, storage backends, corpus size, and hardware.

## 17. Testing strategy

**Unit tests:** permission evaluation, routing, state transitions,
idempotency, queue validation, citation mapping, cache-key scoping.

**Integration tests:** PostgreSQL constraints, object storage, queue
publish/consume, retries, LightRAG adapter, vector/graph persistence,
deletion, provider failures.

**Security tests:** cross-tenant access, cross-workspace retrieval,
IDOR, cache isolation, forged jobs, citation leakage, privilege
escalation, prompt injection, signed URL expiry.

**Performance tests:** API-only, query-only, ingestion-only, mixed
workload, large files, hot workspaces, slow provider, storage
saturation, worker restart.

**Retrieval evaluation:** maintain a versioned dataset of questions,
expected source documents/passages, expected answer facts, scope, and
unanswerable cases. Measure retrieval recall, citation precision, answer
faithfulness, relevance, and abstention behavior.

## 18. Suggested repository structure

``` text
knowledgeos/
├── apps/
│   ├── web/                       # Next.js
│   └── api/                       # FastAPI
├── services/
│   ├── ingestion-worker/
│   ├── query-worker/               # Optional separate pool
│   └── scheduler/
├── packages/
│   ├── domain/
│   ├── auth/
│   ├── database/
│   ├── queue/
│   ├── storage/
│   ├── document-parsers/
│   ├── lightrag-adapter/
│   ├── retrieval/
│   ├── llm-providers/
│   └── observability/
├── infra/
│   ├── docker/
│   ├── compose/
│   ├── terraform/
│   ├── kubernetes/
│   └── monitoring/
├── docs/
│   ├── architecture/
│   ├── api/
│   ├── security/
│   └── adr/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   ├── performance/
│   └── evaluation/
├── scripts/
├── .env.example
├── docker-compose.yml
└── README.md
```

Keep domain logic independent of FastAPI and LightRAG where practical.
Do not leak LightRAG-specific objects into public API contracts.

## 19. Implementation roadmap

### Phase 0 --- Technical validation

-   Pin LightRAG version.
-   Confirm workspace isolation behavior across every store.
-   Test multi-process query and ingestion behavior.
-   Verify document deletion.
-   Verify backend capabilities.
-   Choose supported persistence combination.
-   Record decisions in ADRs.

**Exit:** a technical spike proves the chosen isolation and persistence
approach.

### Phase 1 --- Platform foundation

-   Monorepo, FastAPI, Next.js.
-   PostgreSQL schema and migrations.
-   Authentication and authorization.
-   Tenant/workspace management.
-   Membership and RBAC.
-   Audit events and request IDs.

**Exit:** users can create tenants/workspaces and access only permitted
workspaces.

### Phase 2 --- Document lifecycle

-   Private object storage.
-   Upload sessions and metadata.
-   Queue and ingestion workers.
-   Parsing, extraction, chunking.
-   LightRAG ingestion adapter.
-   Status, retry, and failure handling.

**Exit:** supported documents are indexed into the correct workspace.

### Phase 3 --- Knowledge assistant

-   Workspace-aware query API.
-   Retrieval modes.
-   Answer generation.
-   Citation validation.
-   Insufficient-evidence behavior.
-   Query history and feedback.

**Exit:** authorized users receive grounded answers with valid
citations.

### Phase 4 --- Governance

-   Document versions.
-   Deletion/reprocessing.
-   Audit search.
-   Workspace configuration.
-   Usage and cost tracking.
-   Retention controls.

### Phase 5 --- Scale and resilience

-   Separate query and ingestion pools.
-   Worker autoscaling.
-   API horizontal scaling.
-   Connection pooling and scoped caching.
-   Tracing and dashboards.
-   Staged concurrency and mixed-load tests.
-   Recovery and backup tests.

### Phase 6 --- Advanced capabilities

-   External knowledge connectors.
-   Explicitly granted cross-workspace search.
-   Graph exploration.
-   Retrieval evaluation dashboard.
-   Workspace-specific model policies.
-   Dedicated deployments for selected customers.
-   SSO integrations.

## 20. Architecture Decision Records (ADRs)

  ADR       Decision to document
  --------- -----------------------------------------------------------
  ADR-001   Shared LightRAG runtime vs separate instances
  ADR-002   Isolation mechanism across vector, graph, and KV
  ADR-003   Vector database selection
  ADR-004   Graph database selection
  ADR-005   Redis Streams vs RabbitMQ
  ADR-006   LLM and embedding provider abstraction
  ADR-007   Document deletion and index cleanup
  ADR-008   PostgreSQL RLS vs application authorization + constraints
  ADR-009   ECS vs Kubernetes
  ADR-010   Query concurrency and backpressure

Each ADR records context, options, decision, consequences, security
implications, and validation evidence.

## 21. MVP definition

MVP includes:

-   Authentication.
-   One tenant with multiple workspaces.
-   Workspace membership and roles.
-   PDF and DOCX upload.
-   Private object storage.
-   Durable ingestion queue.
-   Background worker.
-   LightRAG ingestion and query integration.
-   Configured retrieval modes.
-   Answer citations.
-   Workspace-level access enforcement.
-   Document status and retry.
-   Basic audit events.
-   Docker-based local deployment.
-   Integration and isolation tests.

### MVP demonstration

1.  Create `Acme Corporation`.
2.  Create HR, Finance, and Engineering workspaces.
3.  Add different users to each workspace.
4.  Upload separate sample documents.
5.  Ask questions in each workspace.
6.  Verify correct citations.
7.  Attempt unauthorized cross-workspace queries.
8.  Confirm denial without metadata leakage.
9.  Upload multiple documents and observe asynchronous processing.
10. Run a small concurrent query test and inspect latency/errors.

## 22. Definition of done

-   A tenant can create multiple workspaces.
-   Users have scoped permissions.
-   Documents upload and process asynchronously.
-   LightRAG indexes knowledge using a validated isolation strategy.
-   Queries retrieve only authorized knowledge.
-   Answers include verifiable sources.
-   Insufficient evidence is handled explicitly.
-   Failed ingestion can be retried safely.
-   Deletion follows a verified cleanup workflow.
-   Important actions are audited.
-   Operators can investigate failures using logs, metrics, and traces.
-   Automated tests demonstrate tenant/workspace isolation.
-   Local deployment instructions work from a clean checkout.

## 23. Product positioning

**KnowledgeOS --- Enterprise Knowledge Intelligence, Built for Isolation
and Scale.**

KnowledgeOS is not simply a chatbot over PDFs. It is a governed
enterprise knowledge platform connecting document ingestion, graph-aware
retrieval, workspace permissions, grounded AI responses, and scalable
background processing.

Its architectural proposition:

> One centralized knowledge platform. Multiple tenants. Multiple
> workspaces. Isolated knowledge. Independently scalable workloads.

The product must prove three things:

1.  **Correctness:** answers are grounded in authorized knowledge and
    cite sources.
2.  **Isolation:** one tenant/workspace cannot access another's private
    knowledge without an explicit grant.
3.  **Scalability:** query and ingestion workloads scale independently
    against measurable performance objectives.

------------------------------------------------------------------------

## Appendix A --- Local development topology

A practical Docker Compose environment:

``` text
web
api
ingestion-worker
postgres
redis
minio
vector-store
graph-store
observability (optional initially)
```

Use the exact vector and graph services supported by the pinned LightRAG
configuration. Avoid duplicate stores if the chosen backend already
provides the required capability.

## Appendix B --- Environment template

``` dotenv
APP_ENV=development
API_HOST=0.0.0.0
API_PORT=8000

DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://redis:6379/0

OBJECT_STORAGE_ENDPOINT=http://minio:9000
OBJECT_STORAGE_BUCKET=knowledgeos-private
OBJECT_STORAGE_ACCESS_KEY=
OBJECT_STORAGE_SECRET_KEY=

LIGHTRAG_WORKING_DIR=/app/data/lightrag
LIGHTRAG_ADAPTER_MODE=shared

LLM_PROVIDER=
LLM_MODEL=
LLM_API_KEY=

EMBEDDING_PROVIDER=
EMBEDDING_MODEL=
EMBEDDING_API_KEY=

LOG_LEVEL=INFO
```

Template only. Use a secret manager outside local development; never
commit populated secrets.

## Appendix C --- Engineering cautions

1.  Validate exact LightRAG multi-workspace and multi-process behavior
    for the pinned version.
2.  Shared databases do not automatically provide tenant isolation.
3.  Adding API replicas does not necessarily scale a stateful RAG
    runtime safely.
4.  Ingestion must be idempotent; deletion must clean every derived
    representation.
5.  Queue durability depends on broker configuration and operations.
6.  LLM output is not inherently trustworthy; validate evidence and
    citations.
7.  Load-test the complete path, including model-provider and storage
    limits.
8.  Enforce authorization in the backend and data access path, not only
    the frontend.

**End of KnowledgeOS PRD v1.0**
