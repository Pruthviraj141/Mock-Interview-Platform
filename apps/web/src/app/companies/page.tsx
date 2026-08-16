"use client";

import { LayoutShell } from "@/components/layout-shell";
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import Link from "next/link";
import { Building2, ArrowRight, ShieldCheck, HelpCircle } from "lucide-react";

export default function CompaniesPage() {
  const { data: companies, isLoading } = useQuery({
    queryKey: ["companies"],
    queryFn: () => apiClient("/api/v1/companies"),
  });

  return (
    <LayoutShell>
      <div className="container mx-auto py-12 px-4 max-w-5xl">
        <div className="mb-10 text-center">
          <h1 className="text-4xl font-extrabold tracking-tight">Company Intelligence</h1>
          <p className="text-muted-foreground text-lg mt-2">
            Real, evidence-grounded interview data.
          </p>
        </div>

        {isLoading ? (
          <div className="text-center py-12 text-muted-foreground">Loading intelligence data...</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {companies?.map((company: any) => (
              <Link href={`/companies/${company.slug}?role=swe`} key={company.id}>
                <Card className="hover:border-primary/50 transition-colors cursor-pointer h-full">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Building2 className="w-5 h-5 text-primary" />
                      {company.name}
                    </CardTitle>
                    <CardDescription>{company.industry || "Technology"}</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-col gap-2">
                      {company.has_profile ? (
                        <>
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Evidence</span>
                            <span className="font-semibold">{company.evidence_count} claims</span>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Confidence</span>
                            <div className="flex items-center gap-1">
                              {(company.confidence_overall * 100).toFixed(0)}%
                              <ShieldCheck className="w-4 h-4 text-green-500" />
                            </div>
                          </div>
                        </>
                      ) : (
                        <div className="flex items-center justify-between text-sm text-muted-foreground">
                          <span>No profile</span>
                          <HelpCircle className="w-4 h-4" />
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        )}
      </div>
    </LayoutShell>
  );
}
