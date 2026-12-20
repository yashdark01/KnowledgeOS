# KnowledgeOS Web (`web/`)

**Next.js 15.5.14** (App Router, TypeScript, Tailwind CSS) frontend built with **100% Shadcn UI components** (`src/components/ui/*`), **Redux Toolkit (`createAsyncThunk`)**, and a shared **Axios** client (`src/lib/axios.ts`).

## Environment

Copy `.env.example` to `.env.local` for local development. Only browser-safe `NEXT_PUBLIC_*` variables belong here—never backend secrets or API keys.

## Commands

```bash
npm install
npm run dev       # http://127.0.0.1:3000
npm run build     # Production build + type-check
npm test          # Jest + React Testing Library unit & component tests
npm run test:cov  # Jest tests with coverage report
```

Key UI capabilities: strict `HttpOnly` cookie auth middleware & DAL, `/tenants/[tenantId]` **Cross-Workspace Search**, `/workspaces/[workspaceId]/documents` **Bulk Upload** & status polling, `/workspaces/[workspaceId]/assistant` **Ask Question / Search Evidence Only** tabs, and `/workspaces/[workspaceId]/settings` **External Storage Connectors** & retention policy.

See [web/docs/README.md](docs/README.md) for the route map, Redux slices, and UI rules.
