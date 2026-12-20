"use client";

import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import { useEffect } from "react";
import { FileText, LayoutDashboard, MessageSquare, Settings, Users } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { useAppDispatch, useAppSelector } from "@/store";
import { fetchWorkspaceThunk } from "@/store/slices/workspaceSlice";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const pathname = usePathname();
  const dispatch = useAppDispatch();
  const ws = useAppSelector((s) => s.workspace.current);

  useEffect(() => {
    void dispatch(fetchWorkspaceThunk(workspaceId));
  }, [dispatch, workspaceId]);

  const nav = [
    { href: `/workspaces/${workspaceId}/overview`, label: "Overview", icon: LayoutDashboard },
    { href: `/workspaces/${workspaceId}/documents`, label: "Documents", icon: FileText },
    { href: `/workspaces/${workspaceId}/assistant`, label: "Assistant", icon: MessageSquare },
    { href: `/workspaces/${workspaceId}/members`, label: "Members", icon: Users },
    { href: `/workspaces/${workspaceId}/settings`, label: "Settings", icon: Settings },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">
              {ws?.workspace_id === workspaceId ? ws.name : "Workspace"}
            </h1>
            {ws?.workspace_id === workspaceId && <Badge variant="outline">{ws.category}</Badge>}
          </div>
          <p className="font-mono text-xs text-muted-foreground">{workspaceId}</p>
        </div>
        <nav className="flex flex-wrap gap-1">
          {nav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Button key={item.href} variant={active ? "default" : "ghost"} size="sm" asChild>
                <Link href={item.href}>
                  <Icon className="h-4 w-4" />
                  {item.label}
                </Link>
              </Button>
            );
          })}
        </nav>
      </div>
      <Separator />
      {children}
    </div>
  );
}
