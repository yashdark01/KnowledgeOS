"use client";

import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Send, ThumbsDown, ThumbsUp } from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import type { RetrievalMode } from "@/lib/types";
import { useAppDispatch, useAppSelector } from "@/store";
import {
  askQueryThunk,
  fetchQueryHistoryThunk,
  submitFeedbackThunk,
} from "@/store/slices/querySlice";

export default function WorkspaceAssistantPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const dispatch = useAppDispatch();
  const { history, submitting, error } = useAppSelector((s) => s.queries);
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");

  useEffect(() => {
    void dispatch(fetchQueryHistoryThunk(workspaceId));
  }, [dispatch, workspaceId]);

  async function onAsk(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    const res = await dispatch(askQueryThunk({ workspaceId, question, mode }));
    if (askQueryThunk.fulfilled.match(res)) {
      setQuestion("");
    } else {
      toast.error(String(res.payload ?? "Query failed."));
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Knowledge Assistant</CardTitle>
          <CardDescription>
            Ask natural-language questions grounded strictly in authorized workspace documents.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={onAsk} className="space-y-4">
            <div className="w-48 space-y-2">
              <Label>Retrieval Mode</Label>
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
            <Textarea
              required
              minLength={2}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a question about documents in this workspace..."
            />
            {error && (
              <Alert variant="destructive">
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}
            <Button type="submit" disabled={submitting}>
              <Send className="h-4 w-4" />
              {submitting ? "Searching..." : "Ask Question"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <ScrollArea className="h-[480px] pr-3">
        <div className="space-y-4">
          {history.map((item) => (
            <Card key={item.query_id}>
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-base">{item.question}</CardTitle>
                  <Badge variant="outline">{item.mode}</Badge>
                </div>
                <CardDescription className="font-mono text-xs">
                  Trace: {item.trace_id || "—"}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {item.insufficient_evidence ? (
                  <Alert>
                    <AlertTitle>Insufficient evidence</AlertTitle>
                    <AlertDescription>{item.answer}</AlertDescription>
                  </Alert>
                ) : (
                  <p className="text-sm leading-relaxed">{item.answer}</p>
                )}

                {item.citations.length > 0 && (
                  <div className="space-y-2">
                    <p className="text-xs font-medium text-muted-foreground">Sources</p>
                    <div className="flex flex-wrap gap-2">
                      {item.citations.map((c, idx) => (
                        <Badge key={`${c.document_id}-${idx}`} variant="secondary">
                          {c.document_id}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={async () => {
                      const r = await dispatch(
                        submitFeedbackThunk({ queryId: item.query_id, rating: "up" })
                      );
                      if (submitFeedbackThunk.fulfilled.match(r)) toast.success("Feedback saved.");
                    }}
                  >
                    <ThumbsUp className="h-3.5 w-3.5" />
                    Helpful
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={async () => {
                      const r = await dispatch(
                        submitFeedbackThunk({ queryId: item.query_id, rating: "down" })
                      );
                      if (submitFeedbackThunk.fulfilled.match(r)) toast.success("Feedback saved.");
                    }}
                  >
                    <ThumbsDown className="h-3.5 w-3.5" />
                    Not helpful
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </ScrollArea>
    </div>
  );
}
