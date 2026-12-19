"use client";

import { useEffect, useState } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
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
import { fetchAuditEventsThunk } from "@/store/slices/auditSlice";
import { fetchTenantsThunk } from "@/store/slices/tenantSlice";

export default function AuditLogsPage() {
  const dispatch = useAppDispatch();
  const tenants = useAppSelector((s) => s.tenant.tenants);
  const { events, loading, error } = useAppSelector((s) => s.audit);
  const [selected, setSelected] = useState("");

  useEffect(() => {
    void dispatch(fetchTenantsThunk());
  }, [dispatch]);

  useEffect(() => {
    if (!selected && tenants[0]) setSelected(tenants[0].tenant_id);
  }, [tenants, selected]);

  useEffect(() => {
    if (selected) void dispatch(fetchAuditEventsThunk(selected));
  }, [dispatch, selected]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Audit Logs</h1>
          <p className="text-sm text-muted-foreground">
            Traceable history of tenant, workspace, document, and query events.
          </p>
        </div>
        <div className="w-64">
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
                    No audit events yet.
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
