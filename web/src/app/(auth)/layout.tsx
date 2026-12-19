import { Layers, Lock, ShieldCheck, Sparkles } from "lucide-react";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-primary p-10 text-primary-foreground lg:flex">
        <div className="flex items-center gap-2 text-lg font-semibold tracking-tight">
          <Layers className="h-6 w-6" />
          <span>KnowledgeOS</span>
        </div>
        <div className="space-y-6">
          <h1 className="text-3xl font-semibold leading-tight tracking-tight">
            Enterprise Knowledge Intelligence, Built for Isolation and Scale.
          </h1>
          <div className="space-y-4 text-sm text-primary-foreground/80">
            <div className="flex items-start gap-3">
              <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0" />
              <span>Strict server-side tenant &amp; workspace isolation with full audit trails.</span>
            </div>
            <div className="flex items-start gap-3">
              <Sparkles className="mt-0.5 h-5 w-5 shrink-0" />
              <span>Hybrid vector + graph retrieval with grounded citations.</span>
            </div>
            <div className="flex items-start gap-3">
              <Lock className="mt-0.5 h-5 w-5 shrink-0" />
              <span>HttpOnly cookie sessions backed by JWT &amp; bcrypt authentication.</span>
            </div>
          </div>
        </div>
        <p className="text-xs text-primary-foreground/60">
          One platform. Isolated workspaces. Verifiable answers.
        </p>
      </div>
      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md">{children}</div>
      </div>
    </div>
  );
}
