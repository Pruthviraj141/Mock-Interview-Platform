"use client";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

export default function ResultsPage() {
  const { id } = useParams();
  const [polling, setPolling] = useState(true);

  const { data, refetch } = useQuery({
    queryKey: ["evaluation_results", id],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/api/v1/interview/${id}/results`, {
        headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
      });
      if (!res.ok) throw new Error("Failed to fetch results");
      return res.json();
    },
    enabled: !!id,
    refetchInterval: polling ? 5000 : false
  });

  useEffect(() => {
    if (data?.status === "complete") {
      setPolling(false);
    }
  }, [data]);

  if (!data) return <div className="p-8 text-white">Loading...</div>;

  if (data.status !== "complete") {
    return (
      <div className="min-h-screen bg-[#050505] flex items-center justify-center p-4">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin mx-auto mb-6"></div>
          <h2 className="text-2xl font-bold text-white mb-2">Analyzing Performance</h2>
          <p className="text-slate-400 max-w-md mx-auto">{data.message}</p>
        </div>
      </div>
    );
  }

  const { evaluation } = data;
  
  if (evaluation.completeness.includes("insufficient_data")) {
    return (
      <div className="min-h-screen bg-[#050505] flex items-center justify-center p-4">
        <div className="text-center bg-slate-900/50 p-8 rounded-xl border border-slate-800">
          <h2 className="text-2xl font-bold text-red-400 mb-2">Insufficient Data</h2>
          <p className="text-slate-400">The interview ended too early to generate a reliable score.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#050505] p-8 text-white">
      <div className="max-w-4xl mx-auto space-y-8">
        
        <div className="bg-slate-900/50 p-8 rounded-2xl border border-slate-800 backdrop-blur-xl flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold mb-2">Interview Evaluation</h1>
            <p className="text-slate-400">Score generated deterministically based on {evaluation.interviewer_notes.length} grounded interaction notes.</p>
          </div>
          <div className="text-right">
            <div className="text-6xl font-black bg-clip-text text-transparent bg-gradient-to-br from-blue-400 to-indigo-500">
              {evaluation.overall_score}<span className="text-2xl text-slate-500">/100</span>
            </div>
            <div className="text-sm text-slate-500 mt-2">Overall Score</div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <h2 className="text-xl font-bold text-green-400 mb-4 flex items-center gap-2">
              <span className="text-2xl">+</span> Strengths
            </h2>
            <ul className="space-y-3">
              {evaluation.strengths.map((s: string, i: number) => (
                <li key={i} className="flex gap-3 text-slate-300">
                  <div className="mt-1 w-1.5 h-1.5 bg-green-500 rounded-full shrink-0"></div>
                  <span>{s}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
            <h2 className="text-xl font-bold text-red-400 mb-4 flex items-center gap-2">
              <span className="text-2xl">-</span> Areas for Improvement
            </h2>
            <ul className="space-y-3">
              {evaluation.weak_areas.map((w: string, i: number) => (
                <li key={i} className="flex gap-3 text-slate-300">
                  <div className="mt-1 w-1.5 h-1.5 bg-red-500 rounded-full shrink-0"></div>
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800">
          <h2 className="text-xl font-bold text-white mb-6">Dimension Breakdown</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
            {Object.entries(evaluation.dimensions).map(([key, value]: [string, any]) => (
              <div key={key}>
                <div className="flex justify-between mb-2">
                  <span className="text-slate-300 capitalize text-sm">{key.replace(/_/g, ' ')}</span>
                  <span className="font-mono text-sm">{value.score}/10</span>
                </div>
                <div className="w-full bg-slate-800 rounded-full h-1.5 mb-2">
                  <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${value.score * 10}%` }}></div>
                </div>
                <p className="text-xs text-slate-500">{value.rationale}</p>
              </div>
            ))}
          </div>
        </div>
        
        {evaluation.missing_concepts?.length > 0 && (
          <div className="bg-slate-900/50 p-6 rounded-xl border border-amber-900/30 border-slate-800">
            <h2 className="text-xl font-bold text-amber-400 mb-4">Missing Concepts (Grounded)</h2>
            <div className="space-y-4">
              {evaluation.missing_concepts.map((mc: any, idx: number) => (
                <div key={idx} className="p-4 bg-black/30 rounded-lg border border-slate-800 text-sm">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="px-2 py-0.5 bg-amber-500/20 text-amber-300 rounded text-xs">{mc.topic}</span>
                  </div>
                  <p className="text-slate-300"><strong className="text-white">Concept missed:</strong> {mc.concept}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
