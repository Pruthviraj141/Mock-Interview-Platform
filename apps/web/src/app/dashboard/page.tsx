"use client";

import { LayoutShell } from "@/components/layout-shell";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Button } from "@/components/ui/button";
import { useDashboardData } from "@/hooks/queries";
import { useAuth } from "@/lib/api";
import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";

export default function Dashboard() {
  const { data, isLoading } = useDashboardData();
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [user, authLoading, router]);

  if (authLoading) {
    return <LayoutShell><div className="text-center py-20 text-muted-foreground">Loading...</div></LayoutShell>;
  }

  return (
    <LayoutShell>
      <div className="container py-8 px-4 md:px-8">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-8 gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Welcome back, {user?.name || "Student"}</h1>
            <p className="text-muted-foreground">Here is your placement readiness overview.</p>
          </div>
          <Link href="/interview/setup">
            <Button size="lg">Start Practice</Button>
          </Link>
        </div>

        {isLoading ? (
          <div className="text-center py-20 text-muted-foreground">Loading dashboard...</div>
        ) : (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            <Card className="col-span-1 lg:col-span-2">
              <CardHeader>
                <CardTitle>Overall Readiness</CardTitle>
                <CardDescription>Based on your recent mock interviews</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-4">
                  <div className="text-5xl font-bold text-primary">{data?.readinessPercentage}%</div>
                  <div className="flex-1">
                    <Progress value={data?.readinessPercentage || 0} className="h-4" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Current Streak</CardTitle>
                <CardDescription>Keep practicing every day</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-5xl font-bold text-accent">{data?.streak} <span className="text-xl text-muted-foreground font-normal">days</span></div>
              </CardContent>
            </Card>

            <Card className="col-span-1">
              <CardHeader>
                <CardTitle>Target Companies</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {data?.targetCompanies.map(tc => (
                    <div key={tc.company} className="flex flex-col gap-1">
                      <div className="flex justify-between text-sm">
                        <span className="font-medium">{tc.company}</span>
                        <span>{tc.readiness}%</span>
                      </div>
                      <Progress value={tc.readiness || 0} className="h-2" />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className="col-span-1 lg:col-span-2">
              <CardHeader>
                <CardTitle>Areas to Improve</CardTitle>
                <CardDescription>Topics where you scored the lowest</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {data?.weakAreas.map(wa => (
                    <div key={wa.topic} className="flex flex-col gap-1">
                      <div className="flex justify-between text-sm">
                        <span className="font-medium">{wa.topic}</span>
                        <span className="text-destructive font-semibold">{wa.score}%</span>
                      </div>
                      <Progress value={wa.score || 0} className="h-2 [&>div]:bg-destructive" />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
