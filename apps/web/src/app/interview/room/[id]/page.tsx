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
    <LayoutShell>
      <div className="flex-1 flex flex-col md:flex-row overflow-hidden min-h-[calc(100vh-3.5rem)]">
        {/* Left pane: Interview Orb */}
        <div className="flex-1 flex flex-col items-center justify-center bg-card p-8 border-r relative">
          <div className="absolute top-8 text-center w-full">
            <h2 className="text-xl font-bold">Technical Interview</h2>
            <p className="text-muted-foreground text-sm">Phase 3/4: Realtime Voice</p>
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
                <Button size="lg" onClick={handleStart} className="rounded-full px-8 h-16 text-lg">
                  <Play className="w-6 h-6 mr-2" /> Start Interview
                </Button>
              ) : (
                <>
                  <Button 
                    variant={orbState === "listening" ? "destructive" : "secondary"}
                    size="icon" 
                    className="w-16 h-16 rounded-full transition-all"
                    onClick={() => orbState === 'listening' ? endTurn() : null}
                    disabled={orbState !== 'listening'}
                  >
                    {orbState === "listening" ? <Mic className="w-8 h-8" /> : <MicOff className="w-8 h-8" />}
                  </Button>
                  <Link href={`/interview/${params.id}/results`}>
                    <Button variant="outline" className="font-semibold px-8 h-16 rounded-full border-destructive text-destructive hover:bg-destructive hover:text-white">End Interview</Button>
                  </Link>
                </>
              )}
            </div>
            <div className="text-sm text-muted-foreground mt-2">Status: {orbState.toUpperCase()} | Amplitude: {amplitude.toFixed(2)}</div>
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
            {orbState === "interrupted" && (
              <div className="text-sm text-destructive font-medium">AI Interrupted</div>
            )}
          </div>
        </div>
      </div>
    </LayoutShell>
  );
}
