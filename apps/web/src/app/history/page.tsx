"use client";

import { LayoutShell } from "@/components/layout-shell";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { useHistory } from "@/hooks/queries";
import { useAuth } from "@/lib/api";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { format } from "date-fns";
import { Badge } from "@/components/ui/badge";

export default function HistoryPage() {
  const { data, isLoading } = useHistory();
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [companyFilter, setCompanyFilter] = useState("ALL");

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [user, authLoading, router]);

  if (authLoading) {
    return <LayoutShell><div className="text-center py-20 text-muted-foreground font-medium">Loading...</div></LayoutShell>;
  }

  const historyList = data?.history || [];
  
  // Get unique companies for filter
  const companies = Array.from(new Set(historyList.map((h: any) => h.company_id).filter(Boolean)));
  
  const filteredHistory = companyFilter === "ALL" 
    ? historyList 
    : historyList.filter((h: any) => h.company_id === companyFilter);

  return (
    <LayoutShell>
      <div className="container py-8 px-4 md:px-8 bg-background max-w-4xl">
        <h1 className="text-3xl font-heading font-bold tracking-tight text-foreground mb-2">Practice History</h1>
        <p className="text-muted-foreground font-medium mb-8">Review your past mock interviews and evaluation scores.</p>

        {isLoading ? (
          <div className="text-center py-20 text-muted-foreground font-medium">Loading history...</div>
        ) : historyList.length === 0 ? (
          <Card className="shadow-sm rounded-2xl border-border bg-card">
            <CardContent className="flex flex-col items-center justify-center py-16 text-center">
              <h2 className="text-xl font-bold font-heading mb-2">No history yet</h2>
              <p className="text-muted-foreground">You haven't completed any mock interviews.</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-6">
            {/* Filters */}
            <div className="flex gap-2 mb-4">
              <select 
                className="flex h-10 w-[200px] items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                value={companyFilter}
                onChange={(e) => setCompanyFilter(e.target.value)}
              >
                <option value="ALL">All Companies</option>
                {companies.map((c: any) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            {/* List */}
            <div className="grid gap-4">
              {filteredHistory.map((item: any) => (
                <Card key={item.session_id} className="shadow-sm rounded-xl border-border bg-card hover:bg-muted/10 transition-colors">
                  <CardHeader className="pb-2">
                    <div className="flex justify-between items-start">
                      <div>
                        <CardTitle className="text-lg font-bold">{item.company_id || "General"} - {item.role || "SWE"}</CardTitle>
                        <CardDescription className="text-xs font-medium mt-1">
                          {item.created_at ? format(new Date(item.created_at), "PPP p") : "Unknown date"}
                        </CardDescription>
                      </div>
                      {item.overall_score !== null ? (
                        <div className="text-2xl font-heading font-bold text-primary">{item.overall_score}%</div>
                      ) : (
                        <Badge variant="outline" className="text-muted-foreground">Unscored</Badge>
                      )}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="flex items-center gap-2">
                      <Badge variant="secondary" className="capitalize">{item.status?.replace(/_/g, " ")}</Badge>
                      {item.completeness && (
                        <span className="text-xs text-muted-foreground capitalize">
                          Completeness: {item.completeness.replace(/_/g, " ")}
                        </span>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
              {filteredHistory.length === 0 && (
                <div className="text-center py-10 text-muted-foreground">No sessions match your filter.</div>
              )}
            </div>
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
