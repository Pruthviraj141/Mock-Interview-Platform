"use client";
import { LayoutShell } from "@/components/layout-shell";
import { useAuth, fetchWithAuth } from "@/lib/api";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function StudentDrilldown({ params }: { params: { id: string } }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
      } else if (user.role !== "college_admin" && user.role !== "super_admin") {
        setError("Access Denied.");
      } else {
        loadData();
      }
    }
  }, [user, loading, router, params.id]);

  const loadData = async () => {
    try {
      const res = await fetchWithAuth(`/college/students/${params.id}/drilldown`);
      setData(res);
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (loading || (!error && !data)) return <LayoutShell><div className="p-10 text-center">Loading student data...</div></LayoutShell>;

  if (error) {
    return (
      <LayoutShell>
        <div className="container py-10">
          <Link href="/college/dashboard">
            <Button variant="ghost" className="mb-4">← Back to Roster</Button>
          </Link>
          <h1 className="text-3xl font-bold mb-6 text-destructive">Access Denied</h1>
          <div className="text-lg font-medium">{error}</div>
        </div>
      </LayoutShell>
    );
  }

  // Same visual presentation as their personal dashboard
  const isLowConfidence = data.overall_confidence === "low";

  return (
    <LayoutShell>
      <div className="container py-8 px-4 md:px-8 bg-background">
        <Link href="/college/dashboard">
          <Button variant="ghost" className="mb-4 -ml-4">← Back to Roster</Button>
        </Link>
        <div className="mb-8">
          <h1 className="text-3xl font-heading font-bold tracking-tight text-foreground">Student Readiness Drilldown</h1>
          <p className="text-muted-foreground font-medium mt-1">Viewing individual performance data for {params.id}</p>
        </div>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {/* Overall Readiness */}
          <Card className="col-span-1 lg:col-span-2 shadow-sm rounded-2xl border-border bg-card overflow-hidden">
            <CardHeader>
              <CardTitle className="font-bold">Overall Readiness</CardTitle>
            </CardHeader>
            <CardContent>
              {isLowConfidence ? (
                <div className="flex flex-col items-start gap-2">
                  <div className="text-3xl font-bold text-muted-foreground font-heading">
                    {data.overall_readiness}% (Estimated)
                  </div>
                  <p className="text-sm text-muted-foreground">
                    This student has limited data. Scores are estimated.
                  </p>
                  <div className="w-full mt-2 opacity-50">
                    <Progress value={data.overall_readiness || 0} className="h-2" />
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-4">
                  <div className="text-5xl font-bold text-primary font-heading">{data.overall_readiness}%</div>
                  <div className="flex-1">
                    <Progress value={data.overall_readiness || 0} className="h-4" />
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          <Card className="shadow-sm rounded-2xl border-border bg-card">
            <CardHeader>
              <CardTitle className="font-bold">Current Streak</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="text-4xl font-bold text-accent font-heading">
                {data.streak_days} <span className="text-lg text-muted-foreground font-sans font-medium">days</span>
              </div>
            </CardContent>
          </Card>

          <Card className="col-span-1 shadow-sm rounded-2xl border-border bg-card">
            <CardHeader>
              <CardTitle className="font-bold">Target Companies</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4 mb-4">
                {data.per_company?.map((tc: any) => (
                  <div key={tc.company_id} className="flex flex-col gap-1">
                    <div className="flex justify-between text-sm">
                      <span className="font-bold text-foreground">{tc.company_id}</span>
                      <span className="font-medium text-muted-foreground">
                        {tc.readiness === null ? "Not practiced" : `${tc.readiness}%`}
                      </span>
                    </div>
                    {tc.readiness !== null && (
                      <Progress value={tc.readiness || 0} className={`h-2 ${tc.confidence === 'low' ? 'opacity-50' : ''}`} />
                    )}
                  </div>
                ))}
                {(!data.per_company || data.per_company.length === 0) && (
                  <p className="text-sm text-muted-foreground">No target companies.</p>
                )}
              </div>
            </CardContent>
          </Card>

          <Card className="col-span-1 lg:col-span-2 shadow-sm rounded-2xl border-border bg-card">
            <CardHeader>
              <CardTitle className="font-bold">Areas to Improve</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {data.weak_areas?.slice(0, 4).map((wa: any) => (
                  <div key={wa.topic} className="flex flex-col gap-2 p-3 rounded-lg border border-border/50 bg-muted/20">
                    <div className="flex justify-between items-center text-sm">
                      <span className="font-bold text-foreground">{wa.topic}</span>
                      <div className="flex items-center gap-3">
                        <span className="text-destructive font-bold">{wa.current_score}%</span>
                        <span className="text-xs font-medium text-muted-foreground uppercase">{wa.trend}</span>
                      </div>
                    </div>
                    <Progress value={wa.current_score || 0} className="h-1.5 [&>div]:bg-destructive" />
                  </div>
                ))}
                {(!data.weak_areas || data.weak_areas.length === 0) && (
                  <p className="text-sm text-muted-foreground">No weak areas identified yet.</p>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </LayoutShell>
  );
}
