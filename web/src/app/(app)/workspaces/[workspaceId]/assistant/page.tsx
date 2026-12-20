"use client";

import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { Search, Send, ThumbsDown, ThumbsUp } from "lucide-react";
import { toast } from "sonner";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import type { RetrievalMode } from "@/lib/types";
import { useAppDispatch, useAppSelector } from "@/store";
import {
  askQueryThunk,
  fetchQueryHistoryThunk,
  searchEvidenceThunk,
  submitFeedbackThunk,
} from "@/store/slices/querySlice";

export default function WorkspaceAssistantPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const dispatch = useAppDispatch();
  const { history, evidence, submitting, error } = useAppSelector((s) => s.queries);
  const [question, setQuestion] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [ratings, setRatings] = useState<Record<string, "up" | "down">>({});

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

  async function onSearch(e: FormEvent) {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    const res = await dispatch(searchEvidenceThunk({ workspaceId, query: searchQuery, mode }));
    if (searchEvidenceThunk.rejected.match(res)) {
      toast.error(String(res.payload ?? "Evidence search failed."));
    }
  }

  return (
    <Tabs defaultValue="ask" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <TabsList>
          <TabsTrigger value="ask">Ask Assistant</TabsTrigger>
          <TabsTrigger value="search">Search Evidence Only</TabsTrigger>
        </TabsList>
        <div className="flex items-center gap-2">
          <Label className="text-xs text-muted-foreground">Mode</Label>
          <div className="w-36">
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
        </div>
      </div>

      <TabsContent value="ask" className="space-y-6">
        <Card>
          <CardHeader>
            <CardTitle>Knowledge Assistant</CardTitle>
            <CardDescription>
              Ask natural-language questions grounded strictly in authorized workspace documents.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onAsk} className="space-y-4">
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

        <ScrollArea className="h-[460px] pr-3">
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
                      variant={ratings[item.query_id] === "up" ? "default" : "outline"}
                      size="sm"
                      onClick={async () => {
                        const r = await dispatch(
                          submitFeedbackThunk({ queryId: item.query_id, rating: "up" })
                        );
                        if (submitFeedbackThunk.fulfilled.match(r)) {
                          setRatings((prev) => ({ ...prev, [item.query_id]: "up" }));
                          toast.success("Feedback saved.");
                        }
                      }}
                    >
                      <ThumbsUp className="h-3.5 w-3.5" />
                      Helpful
                    </Button>
                    <Button
                      variant={ratings[item.query_id] === "down" ? "destructive" : "outline"}
                      size="sm"
                      onClick={async () => {
                        const r = await dispatch(
                          submitFeedbackThunk({ queryId: item.query_id, rating: "down" })
                        );
                        if (submitFeedbackThunk.fulfilled.match(r)) {
                          setRatings((prev) => ({ ...prev, [item.query_id]: "down" }));
                          toast.success("Feedback saved.");
                        }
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
      </TabsContent>

      <TabsContent value="search" className="space-y-4">
        <Card>
          <CardHeader>
            <CardTitle>Evidence Search</CardTitle>
            <CardDescription>
              Retrieve authorized source snippets directly without LLM answer generation.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={onSearch} className="flex gap-2">
              <Input
                required
                minLength={2}
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search terms or entity name..."
              />
              <Button type="submit" disabled={submitting}>
                <Search className="h-4 w-4" />
                Search
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="space-y-3">
          {evidence.map((c, idx) => (
            <Card key={`${c.document_id}-${idx}`}>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <Badge variant="secondary">{c.document_id}</Badge>
                  {c.score !== null && (
                    <span className="text-xs text-muted-foreground">Score: {c.score}</span>
                  )}
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">{c.snippet}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </TabsContent>
    </Tabs>
  );
}
