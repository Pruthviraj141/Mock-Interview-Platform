"use client";

import { useState, useEffect } from "react";
import { LayoutShell } from "@/components/layout-shell";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useParams, useSearchParams } from "next/navigation";
import { apiClient } from "@/lib/api";
import { ShieldCheck, Loader2, AlertCircle } from "lucide-react";

export default function CompanyDetailPage() {
  const params = useParams();
  const searchParams = useSearchParams();
  const slug = params.slug as string;
  const role = searchParams.get("role") || "swe";

  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    const fetchData = async () => {
      try {
        const res = await apiClient(`/api/v1/companies/${slug}?role=${role}`);
        setData(res);
        if (res.status === "researching") {
          // Poll every 3 seconds if researching
          interval = setTimeout(fetchData, 3000);
        } else {
          setLoading(false);
        }
      } catch (err) {
        console.error(err);
        setLoading(false);
      }
    };
    fetchData();
    return () => clearTimeout(interval);
  }, [slug, role]);

  const getProvenanceColor = (tag: string) => {
    switch (tag) {
      case "Verified": return "bg-green-500/20 text-green-500 hover:bg-green-500/30";
      case "Reported": return "bg-blue-500/20 text-blue-500 hover:bg-blue-500/30";
      case "Inferred": return "bg-yellow-500/20 text-yellow-500 hover:bg-yellow-500/30";
      case "Unknown": return "bg-gray-500/20 text-gray-500 hover:bg-gray-500/30";
      default: return "bg-secondary text-secondary-foreground";
    }
  };

  return (
    <LayoutShell>
      <div className="container mx-auto py-12 px-4 max-w-4xl">
        {loading && !data ? (
          <div className="text-center py-12 text-muted-foreground flex items-center justify-center gap-2">
            <Loader2 className="w-5 h-5 animate-spin" />
            Loading company data...
          </div>
        ) : data?.status === "researching" ? (
          <div className="text-center py-20">
            <Loader2 className="w-12 h-12 animate-spin mx-auto text-primary mb-4" />
            <h2 className="text-2xl font-bold tracking-tight mb-2">Researching {data.company.name}</h2>
            <p className="text-muted-foreground">
              We are currently scouring the web for verified interview processes and technical topics for {role}.
            </p>
          </div>
        ) : (
          <div>
            <div className="mb-8">
              <h1 className="text-4xl font-extrabold tracking-tight capitalize">{data.company.name}</h1>
              <p className="text-muted-foreground text-lg mt-2">
                Interview Intelligence for {role.toUpperCase()}
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              <Card>
                <CardContent className="p-6 flex flex-col items-center justify-center text-center">
                  <div className="text-3xl font-bold mb-1">{data.profile.evidence_count}</div>
                  <div className="text-sm text-muted-foreground">Claims Extracted</div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-6 flex flex-col items-center justify-center text-center">
                  <div className="text-3xl font-bold mb-1">{data.profile.source_count}</div>
                  <div className="text-sm text-muted-foreground">Independent Sources</div>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-6 flex flex-col items-center justify-center text-center">
                  <div className="text-3xl font-bold flex items-center gap-2 mb-1">
                    {(data.profile.confidence_overall * 100).toFixed(0)}%
                    <ShieldCheck className="w-6 h-6 text-green-500" />
                  </div>
                  <div className="text-sm text-muted-foreground">Overall Confidence</div>
                </CardContent>
              </Card>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Common Technical Topics</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {data.profile.common_topics.length > 0 ? (
                  data.profile.common_topics.map((t: any, i: number) => (
                    <div key={i} className="flex items-center justify-between p-4 border rounded-lg bg-card">
                      <div>
                        <div className="font-semibold text-lg">{t.topic}</div>
                        <div className="text-sm text-muted-foreground mt-1">Weight: {t.weight}</div>
                      </div>
                      <Badge className={getProvenanceColor(t.provenance)}>{t.provenance}</Badge>
                    </div>
                  ))
                ) : (
                  <div className="text-muted-foreground italic p-4 text-center">No topic evidence found.</div>
                )}
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
