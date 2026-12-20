"use client";

import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { History, Plus, RefreshCw, RotateCcw, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription } from "@/components/ui/alert";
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
import { Card } from "@/components/ui/card";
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
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { useAppDispatch, useAppSelector } from "@/store";
import {
  bulkUploadDocumentsThunk,
  deleteDocumentThunk,
  fetchDocumentsThunk,
  fetchDocumentStatusThunk,
  fetchDocumentVersionsThunk,
  registerDocumentThunk,
  reprocessDocumentThunk,
  retryDocumentThunk,
  uploadDocumentFileThunk,
} from "@/store/slices/documentSlice";
import type { BulkUploadResponse } from "@/lib/types";

export default function WorkspaceDocumentsPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const dispatch = useAppDispatch();
  const { items, versions, loading, error } = useAppSelector((s) => s.documents);
  const [open, setOpen] = useState(false);
  const [versionOpen, setVersionOpen] = useState(false);
  const [versionDocName, setVersionDocName] = useState("");
  const [filename, setFilename] = useState("policy.txt");
  const [content, setContent] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [bulkOpen, setBulkOpen] = useState(false);
  const [bulkFiles, setBulkFiles] = useState<File[]>([]);
  const [bulkResult, setBulkResult] = useState<BulkUploadResponse | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void dispatch(fetchDocumentsThunk(workspaceId));
  }, [dispatch, workspaceId]);

  // Auto-poll document status while any document is queued or processing
  useEffect(() => {
    const pending = items.filter((d) => d.status === "queued" || d.status === "processing");
    if (pending.length === 0) return;
    const timer = setInterval(() => {
      for (const doc of pending) {
        void dispatch(fetchDocumentStatusThunk(doc.document_id));
      }
    }, 3000);
    return () => clearInterval(timer);
  }, [dispatch, items]);

  async function onUpload(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    const res = selectedFile
      ? await dispatch(uploadDocumentFileThunk({ workspaceId, file: selectedFile }))
      : await dispatch(
          registerDocumentThunk({ workspaceId, filename, mime_type: "text/plain", content })
        );
    setBusy(false);
    if (
      uploadDocumentFileThunk.fulfilled.match(res) ||
      registerDocumentThunk.fulfilled.match(res)
    ) {
      toast.success(`Uploaded "${res.payload.filename}" (${res.payload.status})`);
      setContent("");
      setSelectedFile(null);
      setOpen(false);
    } else {
      toast.error(String(res.payload ?? "Upload failed."));
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold">Documents</h2>
          <p className="text-sm text-muted-foreground">
            Uploaded files stored privately with version history and index controls.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Dialog
            open={bulkOpen}
            onOpenChange={(v) => {
              setBulkOpen(v);
              if (!v) {
                setBulkFiles([]);
                setBulkResult(null);
              }
            }}
          >
            <DialogTrigger asChild>
              <Button variant="outline">
                <Upload className="h-4 w-4" />
                Bulk Upload
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Bulk Upload (up to 10 files)</DialogTitle>
                <DialogDescription>
                  Select multiple PDF, DOCX, TXT, MD, or CSV files to ingest in one batch.
                </DialogDescription>
              </DialogHeader>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (bulkFiles.length === 0) return;
                  setBusy(true);
                  const res = await dispatch(
                    bulkUploadDocumentsThunk({ workspaceId, files: bulkFiles })
                  );
                  setBusy(false);
                  if (bulkUploadDocumentsThunk.fulfilled.match(res)) {
                    setBulkResult(res.payload);
                    toast.success(
                      `Uploaded ${res.payload.succeeded}/${res.payload.total} files.`
                    );
                    void dispatch(fetchDocumentsThunk(workspaceId));
                  } else {
                    toast.error(String(res.payload ?? "Bulk upload failed."));
                  }
                }}
                className="space-y-4"
              >
                <div className="space-y-2">
                  <Label htmlFor="bulk-files">Files</Label>
                  <Input
                    id="bulk-files"
                    type="file"
                    multiple
                    accept=".pdf,.docx,.txt,.md,.csv"
                    onChange={(e) => {
                      setBulkFiles(Array.from(e.target.files ?? []).slice(0, 10));
                      setBulkResult(null);
                    }}
                  />
                </div>
                {bulkResult && (
                  <div className="max-h-48 space-y-1 overflow-y-auto rounded-md border p-2 text-xs">
                    {bulkResult.results.map((r) => (
                      <div key={r.filename} className="flex items-center justify-between gap-2">
                        <span className="truncate">{r.filename}</span>
                        <Badge variant={r.status === "created" ? "secondary" : "destructive"}>
                          {r.status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
                <DialogFooter>
                  <Button type="button" variant="outline" onClick={() => setBulkOpen(false)}>
                    Close
                  </Button>
                  <Button type="submit" disabled={busy || bulkFiles.length === 0}>
                    {busy ? "Uploading..." : `Upload ${bulkFiles.length} file(s)`}
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
          <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="h-4 w-4" />
              Add Document
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Register &amp; index document</DialogTitle>
              <DialogDescription>
                Content is stored in S3/MinIO and indexed for workspace retrieval.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={onUpload} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="doc-file">Upload file (PDF, DOCX, TXT, MD, CSV)</Label>
                <Input
                  id="doc-file"
                  type="file"
                  accept=".pdf,.docx,.txt,.md,.csv"
                  onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
                />
              </div>
              {!selectedFile && (
                <>
                  <div className="space-y-2">
                    <Label htmlFor="doc-filename">Or paste text — Filename</Label>
                    <Input
                      id="doc-filename"
                      required
                      value={filename}
                      onChange={(e) => setFilename(e.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="doc-content">Content</Label>
                    <Textarea
                      id="doc-content"
                      required
                      rows={5}
                      value={content}
                      onChange={(e) => setContent(e.target.value)}
                      placeholder="Paste document text or policy content..."
                    />
                  </div>
                </>
              )}
              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={busy}>
                  {busy ? "Indexing..." : "Upload & Index"}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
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
                <TableHead>Filename</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Version</TableHead>
                <TableHead>Size</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-muted-foreground">
                    No documents uploaded yet.
                  </TableCell>
                </TableRow>
              ) : (
                items.map((doc) => (
                  <TableRow key={doc.document_id}>
                    <TableCell className="font-medium">{doc.filename}</TableCell>
                    <TableCell>
                      <Badge variant={doc.status === "failed" ? "destructive" : "secondary"}>
                        {doc.status}
                      </Badge>
                    </TableCell>
                    <TableCell>v{doc.version}</TableCell>
                    <TableCell>{doc.size_bytes} B</TableCell>
                    <TableCell className="flex justify-end gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={async () => {
                          setVersionDocName(doc.filename);
                          await dispatch(fetchDocumentVersionsThunk(doc.document_id));
                          setVersionOpen(true);
                        }}
                      >
                        <History className="h-3.5 w-3.5" />
                        Versions
                      </Button>
                      {doc.status === "failed" && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={async () => {
                            const r = await dispatch(retryDocumentThunk(doc.document_id));
                            if (retryDocumentThunk.fulfilled.match(r))
                              toast.success("Retry queued.");
                            else toast.error(String(r.payload ?? "Retry failed."));
                          }}
                        >
                          <RotateCcw className="h-3.5 w-3.5" />
                          Retry
                        </Button>
                      )}
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={async () => {
                          const r = await dispatch(reprocessDocumentThunk(doc.document_id));
                          if (reprocessDocumentThunk.fulfilled.match(r))
                            toast.success("Queued reprocess.");
                          else toast.error(String(r.payload ?? "Failed."));
                        }}
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        Reprocess
                      </Button>
                      <AlertDialog>
                        <AlertDialogTrigger asChild>
                          <Button variant="destructive" size="sm">
                            <Trash2 className="h-3.5 w-3.5" />
                            Delete
                          </Button>
                        </AlertDialogTrigger>
                        <AlertDialogContent>
                          <AlertDialogHeader>
                            <AlertDialogTitle>Delete document?</AlertDialogTitle>
                            <AlertDialogDescription>
                              This removes &quot;{doc.filename}&quot; from storage and the workspace
                              index.
                            </AlertDialogDescription>
                          </AlertDialogHeader>
                          <AlertDialogFooter>
                            <AlertDialogCancel>Cancel</AlertDialogCancel>
                            <AlertDialogAction
                              onClick={async () => {
                                const r = await dispatch(deleteDocumentThunk(doc.document_id));
                                if (deleteDocumentThunk.fulfilled.match(r))
                                  toast.success("Document deleted.");
                                else toast.error(String(r.payload ?? "Delete denied."));
                              }}
                            >
                              Confirm delete
                            </AlertDialogAction>
                          </AlertDialogFooter>
                        </AlertDialogContent>
                      </AlertDialog>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        )}
      </Card>

      <Dialog open={versionOpen} onOpenChange={setVersionOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Version History — {versionDocName}</DialogTitle>
            <DialogDescription>Every registered and reprocessed document version.</DialogDescription>
          </DialogHeader>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Version</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Size</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {versions.map((v) => (
                <TableRow key={v.version_id}>
                  <TableCell>v{v.version_number}</TableCell>
                  <TableCell>
                    <Badge variant="outline">{v.status}</Badge>
                  </TableCell>
                  <TableCell>{v.size_bytes} B</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </DialogContent>
      </Dialog>
    </div>
  );
}
