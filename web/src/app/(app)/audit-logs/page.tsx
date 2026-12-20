"use client";

import { useEffect, useState } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useAppDispatch, useAppSelector } from "@/store";
import { fetchAuditEventsThunk, fetchUsageSummaryThunk } from "@/store/slices/auditSlice";
import { fetchTenantsThunk } from "@/store/slices/tenantSlice";

const ACTION_FILTERS = [
  "all",
  "tenant.created",
  "workspace.created",
  "workspace.config_updated",
  "workspace.archived",
  "workspace.member_added",
  "workspace.member_removed",
  "document.uploaded",
  "document.reprocessed",
  "document.deleted",
  "query.executed",
];

export default function AuditLogsPage() {
  const dispatch = useAppDispatch();
  const tenants = useAppSelector((s) => s.tenant.tenants);
  const { events, usage, loading, error } = useAppSelector((s) => s.audit);
  const [selected, setSelected] = useState("");
  const [actionFilter, setActionFilter] = useState("all");

  useEffect(() => {
    void dispatch(fetchTenantsThunk());
  }, [dispatch]);

  useEffect(() => {
    if (!selected && tenants[0]) setSelected(tenants[0].tenant_id);
  }, [tenants, selected]);

  useEffect(() => {
    if (!selected) return;
    void dispatch(
      fetchAuditEventsThunk({
        tenantId: selected,
        action: actionFilter === "all" ? undefined : actionFilter,
      })
    );
    void dispatch(fetchUsageSummaryThunk(selected));
  }, [dispatch, selected, actionFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Audit Logs &amp; Usage</h1>
          <p className="text-sm text-muted-foreground">
            Traceable governance events, token usage, latency, and estimated cost.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="w-56">
            <Select value={selected} onValueChange={setSelected}>
              <SelectTrigger>
                <SelectValue placeholder="Select organization" />
              </SelectTrigger>
              <SelectContent>
                {tenants.map((t) => (
                  <SelectItem key={t.tenant_id} value={t.tenant_id}>
                    {t.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="w-52">
            <Select value={actionFilter} onValueChange={setActionFilter}>
              <SelectTrigger>
                <SelectValue placeholder="Filter action" />
              </SelectTrigger>
              <SelectContent>
                {ACTION_FILTERS.map((a) => (
                  <SelectItem key={a} value={a}>
                    {a === "all" ? "All actions" : a}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          {actionFilter !== "all" && (
            <Button variant="outline" size="sm" onClick={() => setActionFilter("all")}>
              Reset
            </Button>
          )}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader>
            <CardDescription>Total Operations</CardDescription>
            <CardTitle className="text-2xl">{usage?.total_operations ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Total Tokens</CardDescription>
            <CardTitle className="text-2xl">
              {(usage?.total_prompt_tokens ?? 0) + (usage?.total_completion_tokens ?? 0)}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Avg Latency</CardDescription>
            <CardTitle className="text-2xl">{usage?.avg_latency_ms ?? 0} ms</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Estimated Cost</CardDescription>
            <CardTitle className="text-2xl">
              ${(usage?.total_estimated_cost_usd ?? 0).toFixed(4)}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      {error && (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <Card>
        {loading ? (
          <div className="space-y-2 p-6">
            <Skeleton className="h-8 w-full" />
            <Skeleton className="h-8 w-full" />
          </div>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Action</TableHead>
                <TableHead>Resource</TableHead>
                <TableHead>Actor</TableHead>
                <TableHead>Trace ID</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={4} className="text-center text-muted-foreground">
                    No matching audit events.
                  </TableCell>
                </TableRow>
              ) : (
                events.map((ev) => (
                  <TableRow key={ev.event_id}>
                    <TableCell>
                      <Badge variant="outline">{ev.action}</Badge>
                    </TableCell>
                    <TableCell className="font-mono text-xs">{ev.resource_id}</TableCell>
                    <TableCell className="font-mono text-xs">{ev.actor_user_id}</TableCell>
                    <TableCell className="font-mono text-xs text-muted-foreground">
                      {ev.trace_id}
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        )}
      </Card>
    </div>
  );
}
