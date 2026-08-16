"use client";

import { LayoutShell } from "@/components/layout-shell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { useDashboardData } from "@/hooks/queries";
import { useAuth, fetchWithAuth } from "@/lib/api";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

export default function Dashboard() {
  const { data, isLoading, refetch } = useDashboardData();
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [newCompany, setNewCompany] = useState("");
  const [addingCompany, setAddingCompany] = useState(false);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [user, authLoading, router]);

  const handleAddCompany = async () => {
    if (!newCompany.trim()) return;
    setAddingCompany(true);
    try {
      await fetchWithAuth("/me/companies", {
        method: "POST",
        body: JSON.stringify({ company_id: newCompany.trim() })
      });
      setNewCompany("");
      refetch();
    } catch (e) {
      console.error(e);
    } finally {
      setAddingCompany(false);
    }
  };

  if (authLoading) {
    return <LayoutShell><div className="text-center py-20 text-muted-foreground font-medium">Loading...</div></LayoutShell>;
  }

  const isEmpty = !data || data.overall_confidence === null;
  const isLowConfidence = data?.overall_confidence === "low";

  return (
    <LayoutShell>
      <div className="container py-8 px-4 md:px-8 bg-background">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
          <div>
            <h1 className="text-3xl font-heading font-bold tracking-tight text-foreground">Welcome back, {user?.name || "Student"}</h1>
            <p className="text-muted-foreground font-medium mt-1">Here is your placement readiness overview.</p>
          </div>
          <Link href="/interview/setup">
            <Button size="lg" className="font-bold shadow-none rounded-md px-8">Start Practice</Button>
          </Link>
        </div>

        {isLoading ? (
          <div className="text-center py-20 text-muted-foreground font-medium">Loading dashboard...</div>
        ) : isEmpty ? (
          <Card className="shadow-sm rounded-2xl border-border bg-card">
            <CardContent className="flex flex-col items-center justify-center py-24 text-center">
              <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6">
                <span className="text-2xl">🚀</span>
              </div>
              <h2 className="text-2xl font-bold font-heading mb-2">Ready to start?</h2>
              <p className="text-muted-foreground max-w-md mb-8">
                You haven't completed any mock interviews yet. Set up your first practice session to get your baseline readiness score and start tracking your progress.
              </p>
              <Link href="/interview/setup">
                <Button size="lg" className="font-bold">Start Your First Interview</Button>
              </Link>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {/* Overall Readiness */}
            <Card className="col-span-1 lg:col-span-2 shadow-sm rounded-2xl border-border bg-card overflow-hidden relative">
              <CardHeader>
                <CardTitle className="font-bold">Overall Readiness</CardTitle>
                <CardDescription className="font-medium">
                  {isLowConfidence ? "Still building your profile..." : "Based on your recent mock interviews"}
                </CardDescription>
              </CardHeader>
              <CardContent>
                {isLowConfidence ? (
                  <div className="flex flex-col items-start gap-2">
                    <div className="text-3xl font-bold text-muted-foreground font-heading">
                      {data.overall_readiness}% (Estimated)
                    </div>
                    <p className="text-sm text-muted-foreground">
                      Complete a few more sessions to get a confident readiness score.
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

            {/* Streak & Recommendation */}
            <div className="grid gap-6 col-span-1">
              <Card className="shadow-sm rounded-2xl border-border bg-card">
                <CardHeader className="pb-2">
                  <CardTitle className="font-bold text-lg">Current Streak</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-4xl font-bold text-accent font-heading">
                    {data.streak_days} <span className="text-lg text-muted-foreground font-sans font-medium">days</span>
                  </div>
                </CardContent>
              </Card>

              {data.recommended_today && (
                <Card className="shadow-sm rounded-2xl border-border bg-primary/5">
                  <CardHeader className="pb-2">
                    <CardTitle className="font-bold text-lg text-primary">Recommended Today</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="font-medium text-foreground mb-1">
                      {data.recommended_today.type === "company_practice" ? `Practice for ${data.recommended_today.target}` : 
                       data.recommended_today.type === "topic_drill" ? `Drill: ${data.recommended_today.target}` : 
                       "General Practice"}
                    </p>
                    <p className="text-sm text-muted-foreground leading-relaxed">
                      {data.recommended_today.reason}
                    </p>
                  </CardContent>
                </Card>
              )}
            </div>

            {/* Target Companies */}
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
                    <p className="text-sm text-muted-foreground">No target companies added yet.</p>
                  )}
                </div>
                <div className="flex gap-2">
                  <input 
                    type="text" 
                    placeholder="Company name..." 
                    value={newCompany}
                    onChange={e => setNewCompany(e.target.value)}
                    className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring" 
                  />
                  <Button size="sm" onClick={handleAddCompany} disabled={addingCompany || !newCompany.trim()}>Add</Button>
                </div>
              </CardContent>
            </Card>

            {/* Areas to Improve */}
            <Card className="col-span-1 lg:col-span-2 shadow-sm rounded-2xl border-border bg-card">
              <CardHeader>
                <CardTitle className="font-bold">Areas to Improve</CardTitle>
                <CardDescription className="font-medium">Topics where you scored the lowest</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {data.weak_areas?.slice(0, 4).map((wa: any) => (
                    <div key={wa.topic} className="flex flex-col gap-2 p-3 rounded-lg border border-border/50 bg-muted/20">
                      <div className="flex justify-between items-center text-sm">
                        <span className="font-bold text-foreground">{wa.topic}</span>
                        <div className="flex items-center gap-3">
                          <span className="text-destructive font-bold">{wa.current_score}%</span>
                          {wa.trend === "improving" && <TrendingUp className="w-4 h-4 text-emerald-500" title="Improving" />}
                          {wa.trend === "declining" && <TrendingDown className="w-4 h-4 text-destructive" title="Declining" />}
                          {wa.trend === "flat" && <Minus className="w-4 h-4 text-muted-foreground" title="Flat" />}
                          {wa.trend === "insufficient_data" && <span className="text-xs text-muted-foreground ml-1" title="Not enough data">--</span>}
                        </div>
                      </div>
                      <Progress value={wa.current_score || 0} className="h-1.5 [&>div]:bg-destructive" />
                    </div>
                  ))}
                  {(!data.weak_areas || data.weak_areas.length === 0) && (
                    <p className="text-sm text-muted-foreground">No weak areas identified yet. Great job!</p>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
