"use client";

import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Archive, Link2, RefreshCw, Trash2 } from "lucide-react";
import { toast } from "sonner";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { ConnectorType, ExternalConnector, RetrievalMode } from "@/lib/types";
import { useAppDispatch, useAppSelector } from "@/store";
import {
  archiveWorkspaceThunk,
  createConnectorThunk,
  deleteConnectorThunk,
  fetchConnectorsThunk,
  fetchWorkspaceConfigThunk,
  syncConnectorThunk,
  updateWorkspaceConfigThunk,
  updateWorkspaceThunk,
} from "@/store/slices/workspaceSlice";

export default function WorkspaceSettingsPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const dispatch = useAppDispatch();
  const { current: ws, config } = useAppSelector((s) => s.workspace);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("general");
  const [saving, setSaving] = useState(false);

  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [llmAlias, setLlmAlias] = useState("kos-chat-free");
  const [retentionDays, setRetentionDays] = useState("365");
  const [savingCfg, setSavingCfg] = useState(false);

  const [connectors, setConnectors] = useState<ExternalConnector[]>([]);
  const [connName, setConnName] = useState("");
  const [connType, setConnType] = useState<ConnectorType>("https_url");
  const [connTarget, setConnTarget] = useState("");
  const [connBusy, setConnBusy] = useState(false);

  useEffect(() => {
    void dispatch(fetchWorkspaceConfigThunk(workspaceId));
    void dispatch(fetchConnectorsThunk(workspaceId)).then((r) => {
      if (fetchConnectorsThunk.fulfilled.match(r)) setConnectors(r.payload);
    });
  }, [dispatch, workspaceId]);

  useEffect(() => {
    if (ws?.workspace_id === workspaceId) {
      setName(ws.name);
      setDescription(ws.description);
      setCategory(ws.category);
    }
  }, [ws, workspaceId]);

  useEffect(() => {
    if (config?.workspace_id === workspaceId) {
      setMode(config.default_retrieval_mode);
      setLlmAlias(config.llm_model_alias);
      setRetentionDays(String(config.retention_days));
    }
  }, [config, workspaceId]);

  async function onSave(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    const res = await dispatch(updateWorkspaceThunk({ workspaceId, name, description, category }));
    setSaving(false);
    if (updateWorkspaceThunk.fulfilled.match(res)) toast.success("Workspace updated.");
    else toast.error(String(res.payload ?? "Update denied."));
  }

  async function onSaveConfig(e: FormEvent) {
    e.preventDefault();
    setSavingCfg(true);
    const res = await dispatch(
      updateWorkspaceConfigThunk({
        workspaceId,
        default_retrieval_mode: mode,
        llm_model_alias: llmAlias,
        embedding_model_alias: "kos-embed-free",
        ocr_enabled: true,
        retention_days: Math.max(1, Number(retentionDays) || 365),
      })
    );
    setSavingCfg(false);
    if (updateWorkspaceConfigThunk.fulfilled.match(res)) toast.success("Knowledge config saved.");
    else toast.error(String(res.payload ?? "Config update denied."));
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Workspace Settings</CardTitle>
            <Badge variant={ws?.status === "archived" ? "destructive" : "secondary"}>
              {ws?.status ?? "active"}
            </Badge>
          </div>
          <CardDescription>Update workspace metadata (admin only).</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSave} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="set-name">Name</Label>
              <Input id="set-name" value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label htmlFor="set-desc">Description</Label>
              <Textarea
                id="set-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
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
            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save Changes"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Knowledge &amp; Retention Policy</CardTitle>
            <CardDescription>
              Configure default retrieval mode, LiteLLM model alias, and retention period.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onSaveConfig} className="space-y-4">
              <div className="space-y-2">
                <Label>Default Retrieval Mode</Label>
                <Select value={mode} onValueChange={(v) => setMode(v as RetrievalMode)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="hybrid">Hybrid</SelectItem>
                    <SelectItem value="vector">Vector</SelectItem>
                    <SelectItem value="graph">Graph</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label>LLM Model Alias (LiteLLM)</Label>
                <Select value={llmAlias} onValueChange={setLlmAlias}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="kos-chat-free">kos-chat-free (Groq → Gemini → Mistral)</SelectItem>
                    <SelectItem value="kos-chat-openai">kos-chat-openai (Enterprise chain)</SelectItem>
                    <SelectItem value="kos-chat-local">kos-chat-local (Ollama)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="retention-days">Retention (days)</Label>
                <Input
                  id="retention-days"
                  type="number"
                  min={1}
                  max={3650}
                  value={retentionDays}
                  onChange={(e) => setRetentionDays(e.target.value)}
                />
              </div>
              <Button type="submit" disabled={savingCfg}>
                {savingCfg ? "Saving..." : "Save Policy"}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="border-destructive/40">
          <CardHeader>
            <CardTitle className="text-base">Archive Workspace</CardTitle>
            <CardDescription>
              Blocks new document uploads and assistant queries (tenant admin only).
            </CardDescription>
          </CardHeader>
          <CardContent>
            <AlertDialog>
              <AlertDialogTrigger asChild>
                <Button variant="destructive" disabled={ws?.status === "archived"}>
                  <Archive className="h-4 w-4" />
                  {ws?.status === "archived" ? "Archived" : "Archive Workspace"}
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>Archive this workspace?</AlertDialogTitle>
                  <AlertDialogDescription>
                    Users will no longer be able to upload documents or run queries in this
                    workspace.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>Cancel</AlertDialogCancel>
                  <AlertDialogAction
                    onClick={async () => {
                      const r = await dispatch(archiveWorkspaceThunk(workspaceId));
                      if (archiveWorkspaceThunk.fulfilled.match(r))
                        toast.success("Workspace archived.");
                      else toast.error(String(r.payload ?? "Archive denied."));
                    }}
                  >
                    Confirm archive
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          </CardContent>
        </Card>
      </div>

      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Link2 className="h-4 w-4" />
            External Storage Connectors
          </CardTitle>
          <CardDescription>
            Connect an S3 prefix or HTTPS URL list to pull documents directly into this workspace.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setConnBusy(true);
              const config =
                connType === "s3_prefix"
                  ? { bucket: connTarget.split("/")[0], prefix: connTarget.split("/").slice(1).join("/") }
                  : {
                      urls: connTarget
                        .split(",")
                        .map((u) => u.trim())
                        .filter(Boolean),
                    };
              const res = await dispatch(
                createConnectorThunk({
                  workspaceId,
                  name: connName,
                  connector_type: connType,
                  config,
                })
              );
              setConnBusy(false);
              if (createConnectorThunk.fulfilled.match(res)) {
                setConnectors((prev) => [res.payload, ...prev]);
                setConnName("");
                setConnTarget("");
                toast.success(`Connector "${res.payload.name}" added.`);
              } else {
                toast.error(String(res.payload ?? "Failed to create connector."));
              }
            }}
            className="grid gap-3 md:grid-cols-4"
          >
            <Input
              placeholder="Connector name"
              value={connName}
              onChange={(e) => setConnName(e.target.value)}
              required
            />
            <Select value={connType} onValueChange={(v) => setConnType(v as ConnectorType)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="https_url">HTTPS URL List</SelectItem>
                <SelectItem value="s3_prefix">S3 Bucket / Prefix</SelectItem>
              </SelectContent>
            </Select>
            <Input
              placeholder={
                connType === "s3_prefix" ? "my-bucket/docs/" : "https://example.com/policy.txt"
              }
              value={connTarget}
              onChange={(e) => setConnTarget(e.target.value)}
              required
            />
            <Button type="submit" disabled={connBusy}>
              {connBusy ? "Adding..." : "Add Connector"}
            </Button>
          </form>

          {connectors.length === 0 ? (
            <p className="text-sm text-muted-foreground">No external connectors configured yet.</p>
          ) : (
            <div className="space-y-2">
              {connectors.map((c) => (
                <div
                  key={c.connector_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-md border p-3 text-sm"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{c.name}</span>
                      <Badge variant="outline">{c.connector_type}</Badge>
                      <Badge variant={c.status === "error" ? "destructive" : "secondary"}>
                        {c.status}
                      </Badge>
                    </div>
                    {c.last_synced_at && (
                      <p className="text-xs text-muted-foreground">
                        Last synced: {new Date(c.last_synced_at).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        const r = await dispatch(syncConnectorThunk(c.connector_id));
                        if (syncConnectorThunk.fulfilled.match(r)) {
                          toast.success(
                            `Synced ${r.payload.ingested}/${r.payload.fetched} document(s).`
                          );
                        } else {
                          toast.error(String(r.payload ?? "Sync failed."));
                        }
                      }}
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      Sync Now
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={async () => {
                        const r = await dispatch(deleteConnectorThunk(c.connector_id));
                        if (deleteConnectorThunk.fulfilled.match(r)) {
                          setConnectors((prev) =>
                            prev.filter((item) => item.connector_id !== c.connector_id)
                          );
                          toast.success("Connector removed.");
                        }
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
