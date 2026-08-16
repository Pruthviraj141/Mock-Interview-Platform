"use client";
import { LayoutShell } from "@/components/layout-shell";
import { useAuth, fetchWithAuth } from "@/lib/api";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export default function CollegeDashboard() {
  const { user, loading } = useAuth();
  const router = useRouter();
  
  const [dashboardData, setDashboardData] = useState<any>(null);
  const [students, setStudents] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [inviteEmails, setInviteEmails] = useState("");
  const [inviting, setInviting] = useState(false);
  const [inviteMsg, setInviteMsg] = useState("");

  useEffect(() => {
    if (!loading) {
      if (!user) {
        router.push("/login");
      } else if (user.role !== "college_admin" && user.role !== "super_admin") {
        setError("Access Denied: You do not have permission to view this page.");
      } else {
        loadData();
      }
    }
  }, [user, loading, router]);

  const loadData = async () => {
    try {
      const [dashRes, stuRes] = await Promise.all([
        fetchWithAuth("/college/dashboard"),
        fetchWithAuth("/college/students")
      ]);
      
      setDashboardData(dashRes);
      setStudents(stuRes.students || []);
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleInvite = async () => {
    if (!inviteEmails.trim()) return;
    setInviting(true);
    setInviteMsg("");
    try {
      const emails = inviteEmails.split(",").map(e => e.trim()).filter(e => e);
      const res = await fetchWithAuth("/college/invites", {
        method: "POST",
        body: JSON.stringify({ emails })
      });
      setInviteMsg(`Successfully invited ${res.invited?.length || 0} students.`);
      setInviteEmails("");
      loadData();
    } catch (err: any) {
      setInviteMsg(`Error: ${err.message || "Failed to invite students"}`);
    } finally {
      setInviting(false);
    }
  };

  if (loading || (!error && !dashboardData)) return <LayoutShell><div className="p-10 text-center text-muted-foreground">Loading college dashboard...</div></LayoutShell>;

  if (error) {
    return (
      <LayoutShell>
        <div className="container py-10">
          <h1 className="text-3xl font-bold mb-6 text-destructive">Error</h1>
          <div className="text-lg font-medium">{error}</div>
        </div>
      </LayoutShell>
    );
  }

  const analytics = dashboardData?.cohort_analytics || {};
  const seats = dashboardData?.seats || { purchased: 0, used: 0 };
  const leaderboards = dashboardData?.leaderboards || { highest_readiness: [], highest_streak: [] };
  
  const hasConsentedCount = students.filter(s => s.has_consent).length;

  return (
    <LayoutShell>
      <div className="container py-8 px-4 md:px-8 bg-background">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
          <div>
            <h1 className="text-3xl font-heading font-bold tracking-tight">Institutional Dashboard</h1>
            <p className="text-muted-foreground font-medium mt-1">
              Manage your cohort and view aggregate placement readiness.
            </p>
          </div>
          <div className="text-right">
            <div className="text-sm font-medium text-muted-foreground">Seats Used</div>
            <div className="text-2xl font-bold font-heading">
              {seats.used} / {seats.purchased}
            </div>
          </div>
        </div>

        <Tabs defaultValue="overview" className="w-full">
          <TabsList className="mb-6">
            <TabsTrigger value="overview">Cohort Overview</TabsTrigger>
            <TabsTrigger value="students">Student Roster & Invites</TabsTrigger>
            <TabsTrigger value="leaderboards">Leaderboards</TabsTrigger>
          </TabsList>

          <TabsContent value="overview">
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3 mb-6">
              <Card className="shadow-sm rounded-2xl border-border bg-card">
                <CardHeader>
                  <CardTitle className="font-bold">Average Readiness</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="text-5xl font-bold text-primary font-heading">
                    {analytics.average_readiness !== null ? `${analytics.average_readiness}%` : "--%"}
                  </div>
                  <p className="text-sm text-muted-foreground mt-2">
                    Across {analytics.active_student_count} active students
                  </p>
                </CardContent>
              </Card>

              <Card className="col-span-1 shadow-sm rounded-2xl border-border bg-card">
                <CardHeader>
                  <CardTitle className="font-bold">Top Target Companies</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {Object.entries(analytics.per_company_averages || {})
                      .sort((a: any, b: any) => b[1] - a[1])
                      .slice(0, 4)
                      .map(([company, avg]: [string, any]) => (
                        <div key={company} className="flex flex-col gap-1">
                          <div className="flex justify-between text-sm">
                            <span className="font-bold text-foreground">{company}</span>
                            <span className="font-medium text-muted-foreground">{avg}%</span>
                          </div>
                          <Progress value={avg} className="h-2" />
                        </div>
                      ))}
                    {Object.keys(analytics.per_company_averages || {}).length === 0 && (
                      <p className="text-sm text-muted-foreground">No data available.</p>
                    )}
                  </div>
                </CardContent>
              </Card>

              <Card className="col-span-1 shadow-sm rounded-2xl border-border bg-card">
                <CardHeader>
                  <CardTitle className="font-bold">Common Weak Areas</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {Object.entries(analytics.weak_area_frequencies || {})
                      .sort((a: any, b: any) => b[1] - a[1])
                      .slice(0, 4)
                      .map(([topic, count]: [string, any]) => (
                        <div key={topic} className="flex justify-between items-center p-2 rounded-lg border border-border/50 bg-muted/20">
                          <span className="font-bold text-sm text-foreground">{topic}</span>
                          <Badge variant="secondary">{count} students</Badge>
                        </div>
                      ))}
                    {Object.keys(analytics.weak_area_frequencies || {}).length === 0 && (
                      <p className="text-sm text-muted-foreground">No data available.</p>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
            
            <div className="text-xs text-muted-foreground text-right">
              Last updated: {analytics.last_computed_at ? new Date(analytics.last_computed_at).toLocaleString() : "Never"}
            </div>
          </TabsContent>

          <TabsContent value="students">
            <div className="grid gap-6 md:grid-cols-3">
              <div className="col-span-2">
                <Card className="shadow-sm rounded-2xl border-border bg-card">
                  <CardHeader>
                    <CardTitle className="font-bold">Student Roster</CardTitle>
                    <CardDescription>
                      {hasConsentedCount} out of {students.length} students have opted in to share individual data with you.
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="border rounded-lg overflow-hidden">
                      <table className="w-full text-left">
                        <thead className="bg-muted">
                          <tr>
                            <th className="p-3 text-sm font-semibold">Name</th>
                            <th className="p-3 text-sm font-semibold">Email</th>
                            <th className="p-3 text-sm font-semibold">Data Sharing</th>
                            <th className="p-3 text-sm font-semibold">Action</th>
                          </tr>
                        </thead>
                        <tbody>
                          {students.map(s => (
                            <tr key={s.id} className="border-t">
                              <td className="p-3 text-sm font-medium">{s.name}</td>
                              <td className="p-3 text-sm text-muted-foreground">{s.email}</td>
                              <td className="p-3">
                                {s.has_consent ? (
                                  <Badge className="bg-emerald-500/10 text-emerald-600 hover:bg-emerald-500/20 shadow-none border-0">Opted In</Badge>
                                ) : (
                                  <Badge variant="secondary" className="text-muted-foreground">Opted Out</Badge>
                                )}
                              </td>
                              <td className="p-3">
                                {s.has_consent ? (
                                  <Link href={`/college/students/${s.id}`}>
                                    <Button size="sm" variant="outline">View Data</Button>
                                  </Link>
                                ) : (
                                  <Button size="sm" variant="ghost" disabled title="Student has not granted consent">Locked</Button>
                                )}
                              </td>
                            </tr>
                          ))}
                          {students.length === 0 && (
                            <tr>
                              <td colSpan={4} className="p-6 text-center text-muted-foreground">No students in roster yet.</td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              </div>

              <div className="col-span-1">
                <Card className="shadow-sm rounded-2xl border-border bg-card">
                  <CardHeader>
                    <CardTitle className="font-bold">Invite Students</CardTitle>
                    <CardDescription>
                      Enter comma-separated emails
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      <textarea
                        className="flex w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring min-h-[120px]"
                        placeholder="student1@college.edu, student2@college.edu"
                        value={inviteEmails}
                        onChange={(e) => setInviteEmails(e.target.value)}
                      />
                      <Button onClick={handleInvite} disabled={inviting || !inviteEmails.trim()} className="w-full font-bold">
                        {inviting ? "Inviting..." : "Send Invites"}
                      </Button>
                      {inviteMsg && (
                        <p className={`text-sm font-medium ${inviteMsg.startsWith('Error') ? 'text-destructive' : 'text-emerald-500'}`}>
                          {inviteMsg}
                        </p>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </div>
            </div>
          </TabsContent>
          
          <TabsContent value="leaderboards">
             <div className="grid gap-6 md:grid-cols-2">
                <Card className="shadow-sm rounded-2xl border-border bg-card">
                  <CardHeader>
                    <CardTitle className="font-bold">Highest Readiness</CardTitle>
                    <CardDescription>Students who explicitly opted in to leaderboards</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {leaderboards.highest_readiness.map((l: any, i: number) => (
                        <div key={i} className="flex justify-between items-center p-3 rounded-lg border border-border/50 bg-muted/10">
                          <div className="flex items-center gap-3">
                            <span className="font-bold text-muted-foreground w-6 text-right">#{i+1}</span>
                            <span className="font-bold text-foreground">{l.name}</span>
                          </div>
                          <span className="text-primary font-bold font-heading">{l.score}%</span>
                        </div>
                      ))}
                      {leaderboards.highest_readiness.length === 0 && (
                        <p className="text-sm text-muted-foreground">No students have opted in yet.</p>
                      )}
                    </div>
                  </CardContent>
                </Card>

                <Card className="shadow-sm rounded-2xl border-border bg-card">
                  <CardHeader>
                    <CardTitle className="font-bold">Highest Streak</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {leaderboards.highest_streak.map((l: any, i: number) => (
                        <div key={i} className="flex justify-between items-center p-3 rounded-lg border border-border/50 bg-muted/10">
                          <div className="flex items-center gap-3">
                            <span className="font-bold text-muted-foreground w-6 text-right">#{i+1}</span>
                            <span className="font-bold text-foreground">{l.name}</span>
                          </div>
                          <span className="text-accent font-bold font-heading">{l.score} days</span>
                        </div>
                      ))}
                      {leaderboards.highest_streak.length === 0 && (
                        <p className="text-sm text-muted-foreground">No students have opted in yet.</p>
                      )}
                    </div>
                  </CardContent>
                </Card>
             </div>
          </TabsContent>
        </Tabs>
      </div>
    </LayoutShell>
  );
}
