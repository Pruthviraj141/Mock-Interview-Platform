"use client";

import { LayoutShell } from "@/components/layout-shell";
import { AIOrb } from "@/components/ui/orb";
import { Button } from "@/components/ui/button";
import { useInterviewStore } from "@/store/interview";
import { Mic, Square, Play } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";

export default function InterviewRoom({ params }: { params: { id: string } }) {
  const { orbState, setOrbState } = useInterviewStore();
  const [transcript, setTranscript] = useState([
    { role: "interviewer", text: "Hello! Welcome to your mock interview for the software engineering role at TCS. Are you ready to begin?" }
  ]);

  useEffect(() => {
    setOrbState("speaking");
    const t = setTimeout(() => {
      setOrbState("idle");
    }, 3000);
    return () => clearTimeout(t);
  }, [setOrbState]);

  const handleSimulateAnswer = () => {
    setTranscript(prev => [...prev, { role: "student", text: "Yes, I'm ready to begin." }]);
    setOrbState("listening");
    setTimeout(() => {
      setOrbState("thinking");
      setTimeout(() => {
        setOrbState("speaking");
        setTranscript(prev => [...prev, { role: "interviewer", text: "Great. Let's start with a basic question about Data Structures. Can you explain the difference between an Array and a Linked List?" }]);
        setTimeout(() => {
          setOrbState("idle");
        }, 4000);
      }, 1500);
    }, 1500);
  };

  return (
    <LayoutShell>
      <div className="flex-1 flex flex-col md:flex-row overflow-hidden min-h-[calc(100vh-3.5rem)]">
        {/* Left pane: Interview Orb */}
        <div className="flex-1 flex flex-col items-center justify-center bg-card p-8 border-r relative">
          <div className="absolute top-8 text-center w-full">
            <h2 className="text-xl font-bold">Technical Interview</h2>
            <p className="text-muted-foreground text-sm">Phase 1/4: Fundamentals</p>
          </div>
          
          <div className="flex-1 flex items-center justify-center w-full">
            <AIOrb state={orbState} className="w-64 h-64" />
          </div>

          <div className="absolute bottom-16 flex flex-col items-center gap-4">
            <div className="flex items-center gap-4">
              <Button 
                variant={orbState === "listening" ? "destructive" : "default"}
                size="icon" 
                className="w-16 h-16 rounded-full transition-all"
                onClick={handleSimulateAnswer}
              >
                <Mic className="w-8 h-8" />
              </Button>
              <Link href={`/interview/${params.id}/results`}>
                <Button variant="outline" className="font-semibold px-8 h-16 rounded-full border-destructive text-destructive hover:bg-destructive hover:text-white">End Interview</Button>
              </Link>
            </div>
            
            <div className="flex gap-2 text-xs text-muted-foreground mt-4 opacity-50 hover:opacity-100 transition-opacity">
              <span>Dev Controls:</span>
              <button className="underline hover:text-primary" onClick={() => setOrbState("idle")}>Idle</button>
              <button className="underline hover:text-primary" onClick={() => setOrbState("listening")}>Listen</button>
              <button className="underline hover:text-primary" onClick={() => setOrbState("thinking")}>Think</button>
              <button className="underline hover:text-primary" onClick={() => setOrbState("speaking")}>Speak</button>
              <button className="underline hover:text-primary" onClick={() => setOrbState("error")}>Error</button>
            </div>
          </div>
        </div>

        {/* Right pane: Transcript */}
        <div className="w-full md:w-[400px] flex flex-col bg-background border-l">
          <div className="p-4 border-b bg-muted/30">
            <h3 className="font-bold">Live Transcript</h3>
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {transcript.map((msg, idx) => (
              <div key={idx} className={`p-4 rounded-xl ${msg.role === "interviewer" ? "bg-primary/10 border border-primary/20 text-foreground" : "bg-muted ml-8 text-muted-foreground"}`}>
                <div className="text-xs font-semibold uppercase tracking-wider opacity-70 mb-2">
                  {msg.role === "interviewer" ? "AI Interviewer" : "You"}
                </div>
                <p className="text-sm leading-relaxed">{msg.text}</p>
              </div>
            ))}
            {orbState === "thinking" && (
              <div className="text-sm text-accent animate-pulse font-medium">AI is thinking...</div>
            )}
            {orbState === "listening" && (
              <div className="text-sm text-primary animate-pulse flex items-center gap-2 font-medium">
                <Mic className="w-4 h-4" /> Listening...
              </div>
            )}
          </div>
        </div>
      </div>
    </LayoutShell>
  );
}
