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

  useEffect(() => {
    if (state !== "listening" && state !== "speaking") return;
    
    let animationFrameId: number;
    let time = 0;
    
    const animate = () => {
      time += 0.1;
      const wave = Math.sin(time) * 0.5 + Math.sin(time * 2.3) * 0.2 + 0.3;
      const effectiveAmplitude = amplitude > 0 ? amplitude : wave;
      setPulse(1 + effectiveAmplitude * 0.4);
      animationFrameId = requestAnimationFrame(animate);
    };
    
    animate();
    return () => cancelAnimationFrame(animationFrameId);
  }, [state, amplitude]);

  // Section 8 Visual Identity Token mapping
  const stateVariants = {
    idle: {
      scale: 1,
      backgroundColor: "var(--color-ink-raised)",
      borderColor: "var(--color-gold)",
      borderWidth: "1px",
      opacity: 0.3,
      transition: { repeat: Infinity, duration: 4, repeatType: "reverse" as const, ease: "easeInOut" }
    },
    listening: {
      scale: pulse,
      backgroundColor: "var(--color-ink-raised)",
      borderColor: "var(--color-gold)",
      borderWidth: "2px",
      opacity: 1,
    },
    thinking: {
      scale: 1,
      backgroundColor: "var(--color-ink-raised)",
      borderColor: "var(--color-warm-gray)",
      borderWidth: "1px",
      opacity: 0.8,
    },
    speaking: {
      scale: pulse,
      backgroundColor: "var(--color-gold)",
      borderColor: "var(--color-gold)",
      borderWidth: "2px",
      opacity: 1,
    },
    interrupted: {
      scale: 0.8,
      backgroundColor: "var(--color-danger)",
      borderColor: "var(--color-danger)",
      borderWidth: "1px",
      opacity: 0.3,
      transition: { duration: 0.1 }
    },
    error: {
      scale: 1,
      backgroundColor: "var(--color-ink-raised)",
      borderColor: "var(--color-danger)",
      borderWidth: "2px",
      opacity: 1,
    }
  };

  const ringVariants = {
    idle: { rotate: 0, opacity: 0 },
    listening: { rotate: 0, opacity: 0 },
    thinking: { 
      rotate: 360, 
      opacity: 1,
      borderColor: "var(--color-warm-gray)",
      transition: { repeat: Infinity, duration: 3, ease: "linear" as const } 
    },
    speaking: { rotate: 0, opacity: 0 },
    interrupted: { rotate: 0, opacity: 0 },
    error: { rotate: 0, opacity: 0 }
  };

  return (
    <div className={cn("relative flex items-center justify-center w-32 h-32", className)}>
      <motion.div
        className="absolute inset-2 rounded-full border border-dashed"
        variants={ringVariants}
        animate={state}
      />
      
      <motion.div
        className="w-24 h-24 rounded-full flex items-center justify-center"
        variants={stateVariants}
        animate={state}
        initial="idle"
      />
    </div>
  );
}
