"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { API_URL, setAuthToken } from "@/lib/api";

export default function SignupPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState("");
  const router = useRouter();

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!consent) {
      setError("DPDP consent is required.");
      return;
    }

    try {
      const res = await fetch(`${API_URL}/auth/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          email,
          password,
          dpdp_consent: consent,
          consent_version: "v1.0"
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data?.error?.message || data.detail || "Signup failed");
      }
      setAuthToken(data.access_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <LayoutShell>
      <div className="flex-1 flex flex-col items-center justify-center py-10">
        <form onSubmit={handleSignup} className="w-full max-w-sm flex flex-col gap-4 border p-6 rounded-lg shadow-sm">
          <h1 className="text-2xl font-bold mb-2">Create Account</h1>
          {error && <div className="text-destructive text-sm">{error}</div>}
          
          <div className="flex flex-col gap-2">
            <Label htmlFor="name">Name</Label>
            <Input id="name" required value={name} onChange={e => setName(e.target.value)} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="email">Email</Label>
            <Input id="email" type="email" required value={email} onChange={e => setEmail(e.target.value)} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="password">Password</Label>
            <Input id="password" type="password" required value={password} onChange={e => setPassword(e.target.value)} />
          </div>
          <div className="flex items-center gap-2 mt-2">
            <input type="checkbox" id="consent" checked={consent} onChange={e => setConsent(e.target.checked)} />
            <Label htmlFor="consent" className="text-sm font-normal">
              I consent to data processing for AI Arena according to the DPDP Act 2023.
            </Label>
          </div>

          <Button type="submit" className="mt-4">Sign Up</Button>
        </form>
      </div>
    </LayoutShell>
  );
}
