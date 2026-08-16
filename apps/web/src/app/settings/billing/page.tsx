"use client";
import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import { useAuth, fetchWithAuth, API_URL } from "@/lib/api";
import { useState } from "react";
import { useRouter } from "next/navigation";

export default function BillingPage() {
  const { user, loading } = useAuth();
  const router = useRouter();
  const [msg, setMsg] = useState("");

  const handleUpgrade = async () => {
    try {
      setMsg("Initiating checkout...");
      const res = await fetchWithAuth("/billing/checkout", {
        method: "POST",
        body: JSON.stringify({ plan_id: "pro" })
      });
      if (!res.ok) throw new Error("Checkout failed");
      const data = await res.json();
      setMsg(`Checkout successful! Mock Order ID: ${data.order_id}`);
      // In a real flow, this is where Razorpay SDK would be triggered with data.key and data.order_id
    } catch (err: any) {
      setMsg(err.message);
    }
  };

  if (loading) return <LayoutShell><div className="p-10">Loading...</div></LayoutShell>;
  if (!user) {
    if (typeof window !== 'undefined') router.push('/login');
    return null;
  }

  return (
    <LayoutShell>
      <div className="container py-10">
        <h1 className="text-2xl font-bold mb-6">Billing Settings</h1>
        <div className="border p-6 rounded-lg max-w-md">
          <h2 className="text-xl font-semibold">Current Plan: {user.plan || 'Free'}</h2>
          <p className="text-muted-foreground mt-2 mb-4">Upgrade to Pro to unlock unlimited mocks.</p>
          <Button onClick={handleUpgrade}>Upgrade to Pro ($99)</Button>
          {msg && <p className="mt-4 text-sm font-medium">{msg}</p>}
        </div>
      </div>
    </LayoutShell>
  );
}
