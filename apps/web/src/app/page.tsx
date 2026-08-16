import { LayoutShell } from "@/components/layout-shell";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export default function LandingPage() {
  return (
    <LayoutShell>
      <div className="flex-1 flex flex-col items-center justify-center text-center px-4 py-24 bg-gradient-to-b from-background to-primary/5">
        <h1 className="text-4xl md:text-6xl font-bold tracking-tight mb-6 max-w-4xl">
          Master Your Placement Interviews with <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-accent">Real Intelligence</span>
        </h1>
        <p className="text-lg md:text-xl text-muted-foreground mb-10 max-w-2xl">
          A voice-native AI interviewer that adapts in real time to your resume, your target company, and your live performance. Stop practicing with generic scripts.
        </p>
        <div className="flex flex-col sm:flex-row gap-4">
          <Link href="/signup">
            <Button size="lg" className="px-8 w-full sm:w-auto text-lg font-semibold">Start a mock interview</Button>
          </Link>
          <Link href="/pricing">
            <Button variant="outline" size="lg" className="px-8 w-full sm:w-auto text-lg">View Plans</Button>
          </Link>
        </div>
      </div>
      
      <div className="container py-24 px-4 md:px-8">
        <h2 className="text-3xl font-bold text-center mb-16">How it works</h2>
        <div className="grid md:grid-cols-3 gap-12">
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-xl mb-4">1</div>
            <h3 className="text-xl font-bold mb-2">Target your Company</h3>
            <p className="text-muted-foreground">Select from top Indian tech companies. We pre-load real, verified interview patterns and technical rounds.</p>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-xl mb-4">2</div>
            <h3 className="text-xl font-bold mb-2">Live Voice Interview</h3>
            <p className="text-muted-foreground">Talk naturally with our AI Orb. Low latency, real-time interruption, and dynamic follow-up questions.</p>
          </div>
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center text-primary font-bold text-xl mb-4">3</div>
            <h3 className="text-xl font-bold mb-2">Get Evaluated</h3>
            <p className="text-muted-foreground">Receive a detailed breakdown of your technical accuracy, confidence, and communication skills.</p>
          </div>
        </div>
      </div>
    </LayoutShell>
  );
}
