"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { FolderKanban, Plus, Search } from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import type { RetrievalMode } from "@/lib/types";
import { useAppDispatch, useAppSelector } from "@/store";
import { searchCrossWorkspaceThunk } from "@/store/slices/querySlice";
import { createWorkspaceThunk, fetchWorkspacesThunk } from "@/store/slices/tenantSlice";

export default function TenantDetailPage() {
  const { tenantId } = useParams<{ tenantId: string }>();
  const dispatch = useAppDispatch();
  const { workspaces, loading, error } = useAppSelector((s) => s.tenant);
  const { crossWorkspaceResults, submitting: searching } = useAppSelector((s) => s.queries);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [category, setCategory] = useState("general");
  const [creating, setCreating] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchMode, setSearchMode] = useState<RetrievalMode>("hybrid");

  useEffect(() => {
    void dispatch(fetchWorkspacesThunk(tenantId));
  }, [dispatch, tenantId]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    setCreating(true);
    const res = await dispatch(createWorkspaceThunk({ tenantId, name, category }));
    setCreating(false);
    if (createWorkspaceThunk.fulfilled.match(res)) {
      toast.success(`Created workspace "${res.payload.name}"`);
      setName("");
      setOpen(false);
    } else {
      toast.error(String(res.payload ?? "Failed to create workspace."));
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Workspaces</h1>
          <p className="font-mono text-xs text-muted-foreground">{tenantId}</p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="h-4 w-4" />
              New Workspace
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Create workspace</DialogTitle>
              <DialogDescription>
                Each workspace isolates its documents, retrieval index, and member roles.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={onCreate} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="ws-name">Name</Label>
                <Input
                  id="ws-name"
                  required
                  minLength={2}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="HR, Finance, Legal, Engineering..."
                />
              </div>
              <div className="space-y-2">
                <Label>Category</Label>
                <Select value={category} onValueChange={setCategory}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="general">General</SelectItem>
                    <SelectItem value="hr">HR</SelectItem>
                    <SelectItem value="finance">Finance</SelectItem>
                    <SelectItem value="legal">Legal</SelectItem>
                    <SelectItem value="engineering">Engineering</SelectItem>
                    <SelectItem value="operations">Operations</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={creating}>
                  {creating ? "Creating..." : "Create"}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-28 w-full" />
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {workspaces.map((w) => (
            <Link key={w.workspace_id} href={`/workspaces/${w.workspace_id}/overview`}>
              <Card className="h-full transition-colors hover:border-primary/40">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <FolderKanban className="h-5 w-5 text-muted-foreground" />
                    <Badge variant="outline">{w.category}</Badge>
                  </div>
                  <CardTitle className="pt-2">{w.name}</CardTitle>
                  <CardDescription className="font-mono text-xs">{w.workspace_id}</CardDescription>
                </CardHeader>
              </Card>
            </Link>
          ))}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <Search className="h-4 w-4" />
            Cross-Workspace Search
          </CardTitle>
          <CardDescription>
            Search across all active workspaces you are authorized to access within this
            organization. Cross-tenant access is strictly prohibited.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!searchQuery.trim()) return;
              const res = await dispatch(
                searchCrossWorkspaceThunk({ tenantId, query: searchQuery, mode: searchMode })
              );
              if (searchCrossWorkspaceThunk.rejected.match(res)) {
                toast.error(String(res.payload ?? "Cross-workspace search failed."));
              }
            }}
            className="flex flex-col gap-3 sm:flex-row"
          >
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search policies, runbooks, or decisions across workspaces..."
              className="flex-1"
            />
            <Select value={searchMode} onValueChange={(v) => setSearchMode(v as RetrievalMode)}>
              <SelectTrigger className="w-36">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="hybrid">Hybrid</SelectItem>
                <SelectItem value="vector">Vector</SelectItem>
                <SelectItem value="graph">Graph</SelectItem>
              </SelectContent>
            </Select>
            <Button type="submit" disabled={searching}>
              {searching ? "Searching..." : "Search All"}
            </Button>
          </form>

          {crossWorkspaceResults.length > 0 && (
            <div className="space-y-2">
              {crossWorkspaceResults.map((c, idx) => (
                <div
                  key={`${c.workspace_id}-${c.document_id}-${idx}`}
                  className="rounded-md border p-3 text-sm"
                >
                  <div className="mb-1 flex items-center gap-2">
                    <Badge variant="secondary">{c.workspace_name}</Badge>
                    <span className="font-mono text-xs text-muted-foreground">{c.document_id}</span>
                  </div>
                  <p className="text-muted-foreground">{c.snippet}</p>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
