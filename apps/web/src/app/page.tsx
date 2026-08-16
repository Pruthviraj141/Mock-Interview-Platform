import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export default function LandingPage() {
  return (
    <LayoutShell>
      <div className="flex-1 flex flex-col items-center justify-center text-center px-4 py-24 bg-background">
        <h1 className="text-4xl md:text-6xl font-heading font-bold tracking-tight mb-6 max-w-4xl text-foreground">
          Master Your Placement Interviews with <span className="text-primary">Real Intelligence</span>
        </h1>
        <p className="text-lg md:text-xl text-muted-foreground mb-10 max-w-2xl font-medium">
          A voice-native AI interviewer that adapts in real time to your resume, your target company, and your live performance. Stop practicing with generic scripts.
        </p>
        <div className="flex flex-col sm:flex-row gap-4">
          <Link href="/signup">
            <Button size="lg" className="px-8 w-full sm:w-auto text-lg font-bold shadow-none rounded-md">Start a mock interview</Button>
          </Link>
          <Link href="/pricing">
            <Button variant="outline" size="lg" className="px-8 w-full sm:w-auto text-lg font-bold shadow-none rounded-md">View Plans</Button>
          </Link>
        </div>
      </div>
      
      <div className="container py-24 px-4 md:px-8">
        <h2 className="text-3xl font-heading font-bold text-center mb-16 text-foreground">How it works</h2>
        <div className="grid md:grid-cols-3 gap-12">
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-lg bg-card border border-border flex items-center justify-center text-primary font-bold text-2xl mb-4 font-heading shadow-sm">1</div>
            <h3 className="text-xl font-bold mb-2 text-foreground">Target your Company</h3>
            <p className="text-muted-foreground font-medium">Select from top Indian tech companies. We pre-load real, verified interview patterns and technical rounds.</p>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-lg bg-card border border-border flex items-center justify-center text-primary font-bold text-2xl mb-4 font-heading shadow-sm">2</div>
            <h3 className="text-xl font-bold mb-2 text-foreground">Live Voice Interview</h3>
            <p className="text-muted-foreground font-medium">Talk naturally with our AI Orb. Low latency, real-time interruption, and dynamic follow-up questions.</p>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-lg bg-card border border-border flex items-center justify-center text-primary font-bold text-2xl mb-4 font-heading shadow-sm">3</div>
            <h3 className="text-xl font-bold mb-2 text-foreground">Get Evaluated</h3>
            <p className="text-muted-foreground font-medium">Receive a detailed breakdown of your technical accuracy, confidence, and communication skills.</p>
          </div>
        </div>
      </div>
    </LayoutShell>
  );
}
