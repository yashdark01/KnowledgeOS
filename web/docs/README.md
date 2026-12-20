# Web Documentation

## Stack
- **Framework:** Next.js `15.5.14` (App Router, TypeScript)
- **Styling & UI:** Tailwind CSS + **100% Shadcn UI** (`src/components/ui/*`) + `lucide-react` + `sonner` toasts. No raw native HTML interactive controls (`<button>`, `<input>`, `<select>`, `<textarea>`, `<table>`) in `src/app/`.
- **State Management:** Redux Toolkit (`src/store/index.ts`) with `createAsyncThunk` across 6 slices:
  - `authSlice.ts` — register, login, current user, logout
  - `tenantSlice.ts` — tenants & tenant-scoped workspaces
  - `workspaceSlice.ts` — workspace details, update, members, live analytics
  - `documentSlice.ts` — list, register/index, retry, reprocess, delete
  - `querySlice.ts` — ask (`hybrid`/`vector`/`graph`), history, thumbs up/down feedback
  - `auditSlice.ts` — scoped audit events
- **HTTP Client:** Shared Axios instance (`src/lib/axios.ts`) injecting `Authorization: Bearer <token>`, `X-Request-ID`, and parsing PRD §12 error envelopes.

## Route Map
- `/login` — Sign in / Register
- `/dashboard` — Organizations (tenants)
- `/tenants/[tenantId]` — Workspaces list & create
- `/workspaces/[workspaceId]/overview` — Live analytics & workspace status
- `/workspaces/[workspaceId]/documents` — Upload/register, retry, reprocess, delete
- `/workspaces/[workspaceId]/assistant` — Knowledge Assistant chat, citations & feedback
- `/workspaces/[workspaceId]/members` — Scoped member RBAC management
- `/workspaces/[workspaceId]/settings` — Workspace metadata settings
- `/audit-logs` — Tenant-scoped audit event viewer
