"use client";

import { useState, useRef } from "react";
import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { UploadCloud, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { apiClient } from "@/lib/api";
import { useAuthStore } from "@/hooks/store";

export default function OnboardingPage() {
  const router = useRouter();
  const token = useAuthStore((state) => state.token);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState<"idle" | "uploading" | "processing" | "success" | "sparse" | "error">("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [profile, setProfile] = useState<any>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    
    setUploading(true);
    setStatus("uploading");
    
    try {
      const formData = new FormData();
      formData.append("file", file);
      
      // Upload using raw fetch since apiClient assumes JSON
      const res = await fetch("http://localhost:8000/api/v1/resume/upload", {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${token}`
        },
        body: formData,
      });
      
      if (!res.ok) {
        throw new Error("Failed to upload resume");
      }
      
      const data = await res.json();
      const resumeId = data.resume_id;
      
      // Poll status
      setStatus("processing");
      pollStatus(resumeId);
      
    } catch (err: any) {
      console.error(err);
      setStatus("error");
      setErrorMsg(err.message || "Failed to upload");
      setUploading(false);
    }
  };

  const pollStatus = (resumeId: string) => {
    const interval = setInterval(async () => {
      try {
        const res = await apiClient(`/api/v1/resume/status/${resumeId}`);
        if (res.status === "parsed" || res.status === "sparse") {
          clearInterval(interval);
          setStatus(res.status);
          setProfile(res.profile);
          setUploading(false);
        } else if (res.status === "failed") {
          clearInterval(interval);
          setStatus("error");
          setErrorMsg(res.parse_error || "Failed to parse resume");
          setUploading(false);
        }
      } catch (err) {
        console.error("Error polling", err);
      }
    }, 2000);
  };

  return (
    <LayoutShell>
      <div className="container py-12 max-w-3xl mx-auto px-4">
        <div className="text-center mb-8">
          <h1 className="text-4xl font-extrabold tracking-tight mb-2">Resume Intelligence</h1>
          <p className="text-muted-foreground text-lg">
            Upload your resume to personalize your interview experience.
          </p>
        </div>

        <Card className="border-border/50 bg-background/50 backdrop-blur-xl shadow-xl">
          <CardHeader>
            <CardTitle>Upload Document</CardTitle>
            <CardDescription>We support PDF and DOCX formats.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            
            {status === "idle" && (
              <div 
                className="border-2 border-dashed border-muted-foreground/25 rounded-xl p-12 text-center hover:bg-muted/50 transition-colors cursor-pointer"
                onClick={() => fileInputRef.current?.click()}
              >
                <input 
                  type="file" 
                  ref={fileInputRef} 
                  onChange={handleFileChange} 
                  accept=".pdf,.docx" 
                  className="hidden" 
                />
                <UploadCloud className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
                <h3 className="text-lg font-semibold mb-1">Click to browse</h3>
                <p className="text-sm text-muted-foreground">
                  {file ? file.name : "or drag and drop your file here"}
                </p>
              </div>
            )}

            {(status === "uploading" || status === "processing") && (
              <div className="py-12 text-center space-y-4">
                <Loader2 className="w-12 h-12 mx-auto text-primary animate-spin" />
                <h3 className="text-lg font-semibold">
                  {status === "uploading" ? "Uploading..." : "Extracting Intelligence..."}
                </h3>
                <p className="text-sm text-muted-foreground">
                  Analyzing structure, verifying grounding, and chunking embeddings.
                </p>
              </div>
            )}

            {status === "error" && (
              <div className="py-8 text-center space-y-4">
                <AlertCircle className="w-12 h-12 mx-auto text-destructive" />
                <h3 className="text-lg font-semibold text-destructive">Processing Failed</h3>
                <p className="text-sm text-muted-foreground">{errorMsg}</p>
                <Button variant="outline" onClick={() => setStatus("idle")}>Try Again</Button>
              </div>
            )}

            {(status === "success" || status === "parsed" || status === "sparse") && profile && (
              <div className="space-y-6">
                <div className="flex items-center gap-3 p-4 bg-green-500/10 border border-green-500/20 text-green-500 rounded-lg">
                  <CheckCircle2 className="w-6 h-6" />
                  <div>
                    <h4 className="font-semibold">
                      {status === "sparse" ? "Sparse Profile Detected" : "Resume Parsed Successfully"}
                    </h4>
                    <p className="text-sm opacity-90">
                      {status === "sparse" 
                        ? "Your resume has limited data, but we've adapted our engine to accommodate you."
                        : "We've successfully extracted and verified your experience."}
                    </p>
                  </div>
                </div>

                <div className="space-y-4 border rounded-lg p-4 bg-card">
                  <h3 className="font-semibold text-lg border-b pb-2">Extracted Profile</h3>
                  
                  <div>
                    <span className="text-sm text-muted-foreground font-medium uppercase tracking-wider">Skills</span>
                    <div className="flex flex-wrap gap-2 mt-2">
                      {profile.skills.length > 0 ? profile.skills.map((s: any, i: number) => (
                        <span key={i} className="px-2 py-1 bg-secondary text-secondary-foreground rounded-md text-sm">
                          {s.name}
                        </span>
                      )) : <span className="text-sm text-muted-foreground">No skills detected</span>}
                    </div>
                  </div>

                  <div>
                    <span className="text-sm text-muted-foreground font-medium uppercase tracking-wider">Projects</span>
                    <ul className="mt-2 space-y-2">
                      {profile.projects.length > 0 ? profile.projects.map((p: any, i: number) => (
                        <li key={i} className="text-sm border-l-2 border-primary pl-3">
                          <span className="font-semibold block">{p.title}</span>
                          <span className="text-muted-foreground">{p.description}</span>
                        </li>
                      )) : <span className="text-sm text-muted-foreground">No projects detected</span>}
                    </ul>
                  </div>
                </div>
              </div>
            )}

            {status === "idle" && (
              <Button 
                className="w-full" 
                size="lg" 
                disabled={!file || uploading} 
                onClick={handleUpload}
              >
                Start Extraction
              </Button>
            )}

            {(status === "parsed" || status === "sparse") && (
              <Button 
                className="w-full" 
                size="lg" 
                onClick={() => router.push("/dashboard")}
              >
                Continue to Dashboard
              </Button>
            )}

          </CardContent>
        </Card>
      </div>
    </LayoutShell>
  );
}
