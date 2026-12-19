"use client";

import { useParams } from "next/navigation";
import { useEffect } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { useAppDispatch, useAppSelector } from "@/store";
import { fetchAnalyticsThunk } from "@/store/slices/workspaceSlice";

export default function WorkspaceOverviewPage() {
  const { workspaceId } = useParams<{ workspaceId: string }>();
  const dispatch = useAppDispatch();
  const { current, analytics, loading, error } = useAppSelector((s) => s.workspace);

  useEffect(() => {
    void dispatch(fetchAnalyticsThunk(workspaceId));
  }, [dispatch, workspaceId]);

  if (loading && !analytics) return <Skeleton className="h-40 w-full" />;
  if (error) {
    return (
      <Alert variant="destructive">
        <AlertDescription>{error}</AlertDescription>
      </Alert>
    );
  }

  const totalFeedback = (analytics?.feedback_up ?? 0) + (analytics?.feedback_down ?? 0);
  const positivePct =
    totalFeedback > 0 ? Math.round(((analytics?.feedback_up ?? 0) / totalFeedback) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader>
            <CardDescription>Documents</CardDescription>
            <CardTitle className="text-3xl">{analytics?.total_documents ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Queries Executed</CardDescription>
            <CardTitle className="text-3xl">{analytics?.total_queries ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Insufficient Evidence</CardDescription>
            <CardTitle className="text-3xl">{analytics?.insufficient_evidence_queries ?? 0}</CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>Positive Feedback</CardDescription>
            <CardTitle className="text-3xl">{totalFeedback > 0 ? `${positivePct}%` : "—"}</CardTitle>
          </CardHeader>
          <CardContent>
            <Progress value={positivePct} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Workspace Details</CardTitle>
          <CardDescription>{current?.description || "No description set."}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <Badge variant="secondary">Status: {current?.status ?? "active"}</Badge>
          {Object.entries(analytics?.documents_by_status ?? {}).map(([st, count]) => (
            <Badge key={st} variant="outline">
              {st}: {count}
            </Badge>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
