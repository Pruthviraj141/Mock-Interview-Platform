"use client";

import { LayoutShell } from "@/components/layout-shell";
import { AIOrb } from "@/components/ui/orb";
import { Button } from "@/components/ui/button";
import { Mic, MicOff, Square, Play } from "lucide-react";
import Link from "next/link";
import { useState, useEffect } from "react";
import { useGeminiLive } from "@/hooks/useGeminiLive";

export default function InterviewRoom({ params }: { params: { id: string } }) {
  const { orbState, amplitude, transcript, errorMsg, connect, interruptAI, endTurn } = useGeminiLive(params.id);
  const [hasStarted, setHasStarted] = useState(false);

  const handleStart = async () => {
    setHasStarted(true);
    await connect();
  };

  return (
    <div className="dark-room h-full flex flex-col min-h-screen bg-background text-foreground">
      <LayoutShell>
        <div className="flex-1 flex flex-col md:flex-row overflow-hidden min-h-[calc(100vh-3.5rem)]">
          {/* Left pane: Interview Orb */}
          <div className="flex-1 flex flex-col items-center justify-center bg-background p-8 border-r border-border relative">
            <div className="absolute top-8 text-center w-full">
              <h2 className="text-2xl font-heading font-bold">Technical Interview</h2>
              <p className="text-muted-foreground text-sm font-medium mt-1">Phase 3/4: Realtime Voice</p>
            </div>
            
            <div className="flex-1 flex items-center justify-center w-full">
              {errorMsg ? (
                <div className="text-center">
                  <div className="text-destructive font-bold text-xl mb-2">Connection Error</div>
                  <div className="text-muted-foreground">{errorMsg}</div>
                  <Button onClick={connect} className="mt-4">Try Reconnecting</Button>
                </div>
              ) : (
                 <AIOrb state={orbState} className="w-64 h-64" />
              )}
            </div>

            <div className="absolute bottom-16 flex flex-col items-center gap-4">
              <div className="flex items-center gap-4">
                {!hasStarted ? (
                  <Button size="lg" onClick={handleStart} className="rounded-md px-8 h-16 text-lg font-bold shadow-none">
                    <Play className="w-6 h-6 mr-2" /> Start Interview
                  </Button>
                ) : (
                  <>
                    <Button 
                      variant={orbState === "listening" ? "destructive" : "secondary"}
                      size="icon" 
                      className="w-16 h-16 rounded-md transition-all shadow-none"
                      onClick={() => orbState === 'listening' ? endTurn() : null}
                      disabled={orbState !== 'listening'}
                    >
                      {orbState === "listening" ? <Mic className="w-8 h-8" /> : <MicOff className="w-8 h-8" />}
                    </Button>
                    <Link href={`/interview/${params.id}/results`}>
                      <Button variant="outline" className="font-semibold px-8 h-16 rounded-md border-border text-foreground hover:bg-muted shadow-none">End Interview</Button>
                    </Link>
                  </>
                )}
              </div>
              <div className="text-sm text-muted-foreground mt-2 font-mono">Status: {orbState.toUpperCase()} | Amplitude: {amplitude.toFixed(2)}</div>
            </div>
          </div>

          {/* Right pane: Transcript */}
          <div className="w-full md:w-[400px] flex flex-col bg-card border-l border-border">
            <div className="p-4 border-b border-border bg-background">
              <h3 className="font-bold font-heading">Live Transcript</h3>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {transcript.map((msg, idx) => (
                <div key={idx} className={`p-4 rounded-lg border ${msg.role === "interviewer" ? "bg-background border-border text-foreground" : "bg-card border-border ml-8 text-muted-foreground"}`}>
                  <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                    {msg.role === "interviewer" ? "AI Interviewer" : "You"}
                  </div>
                  <p className="text-sm leading-relaxed">{msg.text}</p>
                </div>
              ))}
              {orbState === "thinking" && (
                <div className="text-sm text-muted-foreground animate-pulse font-medium">AI is thinking...</div>
              )}
              {orbState === "listening" && (
                <div className="text-sm text-primary animate-pulse flex items-center gap-2 font-medium">
                  <Mic className="w-4 h-4" /> Listening...
                </div>
              )}
              {orbState === "interrupted" && (
                <div className="text-sm text-destructive font-medium">AI Interrupted</div>
              )}
            </div>
          </div>
        </div>
      </LayoutShell>
    </div>
  );
}
