"use client";

import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import Link from "next/link";
import { useCompanies } from "@/hooks/queries";

export default function SetupInterview() {
  const { data: companies, isLoading } = useCompanies();

  return (
    <LayoutShell>
      <div className="container py-12 max-w-2xl px-4">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-bold tracking-tight">Setup Mock Interview</h1>
          <p className="text-muted-foreground mt-2">Configure your session settings</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Session Configuration</CardTitle>
            <CardDescription>Select your target role and company</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-2">
              <Label>Target Company</Label>
              <Select>
                <SelectTrigger>
                  <SelectValue placeholder={isLoading ? "Loading companies..." : "Select a company"} />
                </SelectTrigger>
                <SelectContent>
                  {companies?.map(c => (
                    <SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Role</Label>
              <Select defaultValue="swe">
                <SelectTrigger>
                  <SelectValue placeholder="Select role" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="swe">Software Engineer</SelectItem>
                  <SelectItem value="fe">Frontend Engineer</SelectItem>
                  <SelectItem value="be">Backend Engineer</SelectItem>
                  <SelectItem value="ds">Data Scientist</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Interviewer Persona</Label>
              <Select defaultValue="friendly">
                <SelectTrigger>
                  <SelectValue placeholder="Select persona" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="friendly">Friendly & Supportive</SelectItem>
                  <SelectItem value="professional">Standard Professional</SelectItem>
                  <SelectItem value="strict">Strict & Challenging</SelectItem>
                  <SelectItem value="faang">FAANG Style (Deep Technical)</SelectItem>
                  <SelectItem value="hr">HR / Behavioral</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="pt-4">
              <Link href={`/interview/room/${Math.random().toString(36).substring(7)}`}>
                <Button className="w-full text-lg" size="lg">Start Interview Now</Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </LayoutShell>
  );
}
