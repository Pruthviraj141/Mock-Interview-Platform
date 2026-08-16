"use client";

import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export type OrbState = "idle" | "listening" | "thinking" | "speaking" | "interrupted" | "error";

interface OrbProps {
  state: OrbState;
  amplitude?: number; // 0 to 1
  className?: string;
}

export function AIOrb({ state, amplitude = 0, className }: OrbProps) {
  const [pulse, setPulse] = useState(1);

  // Generate a smooth mock amplitude if not provided when listening/speaking
  useEffect(() => {
    if (state !== "listening" && state !== "speaking") return;
    
    let animationFrameId: number;
    let time = 0;
    
    const animate = () => {
      time += 0.1;
      // create a pseudo-random wave
      const wave = Math.sin(time) * 0.5 + Math.sin(time * 2.3) * 0.2 + 0.3;
      const effectiveAmplitude = amplitude > 0 ? amplitude : wave;
      setPulse(1 + effectiveAmplitude * 0.3);
      animationFrameId = requestAnimationFrame(animate);
    };
    
    animate();
    return () => cancelAnimationFrame(animationFrameId);
  }, [state, amplitude]);

  const stateVariants = {
    idle: {
      scale: 1,
      opacity: 0.8,
      boxShadow: "0px 0px 10px 2px rgba(99, 102, 241, 0.3)",
      borderColor: "rgba(99, 102, 241, 0.5)"
    },
    listening: {
      scale: pulse,
      opacity: 1,
      boxShadow: `0px 0px ${20 + pulse * 10}px ${5 + pulse * 5}px rgba(99, 102, 241, 0.6)`,
      borderColor: "rgba(99, 102, 241, 1)"
    },
    thinking: {
      scale: [1, 1.05, 1],
      opacity: [0.8, 1, 0.8],
      boxShadow: "0px 0px 15px 4px rgba(245, 158, 11, 0.6)",
      borderColor: "rgba(245, 158, 11, 0.8)",
      transition: { repeat: Infinity, duration: 1.5, ease: "easeInOut" as const }
    },
    speaking: {
      scale: pulse,
      opacity: 1,
      boxShadow: `0px 0px ${25 + pulse * 15}px ${10 + pulse * 10}px rgba(20, 184, 166, 0.7)`,
      borderColor: "rgba(20, 184, 166, 1)"
    },
    interrupted: {
      scale: 0.9,
      opacity: 0.5,
      boxShadow: "0px 0px 5px 1px rgba(239, 68, 68, 0.4)",
      borderColor: "rgba(239, 68, 68, 0.5)",
      transition: { duration: 0.2 }
    },
    error: {
      scale: 1,
      opacity: 0.9,
      boxShadow: "0px 0px 20px 5px rgba(239, 68, 68, 0.8)",
      borderColor: "rgba(239, 68, 68, 1)",
      transition: { repeat: Infinity, duration: 0.5, repeatType: "reverse" as const }
    }
  };

  const ringVariants = {
    idle: { rotate: 0 },
    listening: { rotate: 360, transition: { repeat: Infinity, duration: 10, ease: "linear" as const } },
    thinking: { rotate: -360, transition: { repeat: Infinity, duration: 4, ease: "linear" as const } },
    speaking: { rotate: 360, transition: { repeat: Infinity, duration: 3, ease: "linear" as const } },
    interrupted: { rotate: 0 },
    error: { rotate: 0 }
  };

  return (
    <div className={cn("relative flex items-center justify-center w-32 h-32", className)}>
      <motion.div
        className="absolute inset-0 rounded-full border-2 border-dashed border-primary/30"
        variants={ringVariants}
        animate={state}
      />
      <motion.div
        className="absolute inset-2 rounded-full border border-primary/20"
        variants={ringVariants}
        animate={state}
        style={{ animationDirection: "reverse" }}
      />
      
      <motion.div
        className="w-20 h-20 rounded-full bg-gradient-to-br from-primary to-accent border-2 flex items-center justify-center"
        variants={stateVariants}
        animate={state}
        initial="idle"
      >
        <div className="w-10 h-10 rounded-full bg-background/20 backdrop-blur-sm" />
      </motion.div>
    </div>
  );
}
