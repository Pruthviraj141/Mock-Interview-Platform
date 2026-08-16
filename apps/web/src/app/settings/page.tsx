"use client";
import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

interface ProviderSettings {
  provider_preference: string | null;
  provider_model_preference: string | null;
  has_api_key: boolean;
  usage_allowance: number;
  usage_consumed: number;
}

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [selectedProvider, setSelectedProvider] = useState<string>("automatic");
  const [selectedModel, setSelectedModel] = useState<string>("default");
  const [apiKey, setApiKey] = useState("");
  const [models, setModels] = useState<string[]>([]);
  
  const { data: settings, isLoading } = useQuery<ProviderSettings>({
    queryKey: ["provider_settings"],
    queryFn: async () => {
      const res = await fetch("http://localhost:8000/api/v1/me/settings/provider", {
        headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
      });
      if (!res.ok) throw new Error("Failed to fetch settings");
      return res.json();
    }
  });

  useEffect(() => {
    if (settings) {
      setSelectedProvider(settings.provider_preference || "automatic");
      setSelectedModel(settings.provider_model_preference || "default");
    }
  }, [settings]);

  useEffect(() => {
    if (selectedProvider !== "automatic") {
      fetch(`http://localhost:8000/api/v1/me/settings/models/${selectedProvider}`, {
        headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
      })
      .then(r => r.json())
      .then(d => {
        if (d.models) setModels(d.models);
      })
      .catch(console.error);
    } else {
      setModels([]);
    }
  }, [selectedProvider]);

  const mutation = useMutation({
    mutationFn: async (data: any) => {
      const res = await fetch("http://localhost:8000/api/v1/me/settings/provider", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${localStorage.getItem("token")}`
        },
        body: JSON.stringify(data)
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Failed to update settings");
      }
      return res.json();
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["provider_settings"] });
      setApiKey("");
      alert("Settings saved successfully!");
    },
    onError: (e: any) => {
      alert(`Error: ${e.message}`);
    }
  });

  if (isLoading) return <div className="p-8 text-white">Loading settings...</div>;

  const usagePercent = settings ? Math.min(100, Math.round((settings.usage_consumed / settings.usage_allowance) * 100)) : 0;

  return (
    <div className="p-8 text-white max-w-3xl mx-auto">
      <h1 className="text-3xl font-bold mb-8 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-500">
        AI Provider Settings
      </h1>
      
      <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 mb-8 backdrop-blur-xl">
        <h2 className="text-xl font-semibold mb-4 text-slate-200">Usage</h2>
        <div className="mb-2 flex justify-between text-sm text-slate-400">
          <span>{settings?.usage_consumed.toLocaleString()} tokens used</span>
          <span>{settings?.usage_allowance.toLocaleString()} tokens limit</span>
        </div>
        <div className="w-full bg-slate-800 rounded-full h-2.5">
          <div className="bg-gradient-to-r from-blue-500 to-purple-600 h-2.5 rounded-full" style={{ width: `${usagePercent}%` }}></div>
        </div>
      </div>

      <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 backdrop-blur-xl">
        <h2 className="text-xl font-semibold mb-4 text-slate-200">Bring Your Own Key (BYOK)</h2>
        
        <div className="mb-6">
          <label className="block text-sm font-medium text-slate-400 mb-2">Provider Preference</label>
          <select 
            value={selectedProvider}
            onChange={(e) => setSelectedProvider(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-white focus:ring-2 focus:ring-blue-500 outline-none transition-all"
          >
            <option value="automatic">Automatic Free Tier</option>
            <option value="openai">OpenAI</option>
            <option value="gemini">Google Gemini</option>
            <option value="anthropic">Anthropic</option>
            <option value="groq">Groq</option>
            <option value="openrouter">OpenRouter</option>
          </select>
        </div>

        {selectedProvider !== "automatic" && (
          <>
            <div className="mb-6">
              <label className="block text-sm font-medium text-slate-400 mb-2">Model Preference (Dynamic)</label>
              <select 
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-white focus:ring-2 focus:ring-blue-500 outline-none transition-all"
              >
                <option value="default">Provider Default</option>
                {models.map(m => <option key={m} value={m}>{m}</option>)}
              </select>
            </div>

            <div className="mb-6">
              <label className="block text-sm font-medium text-slate-400 mb-2">
                API Key {settings?.has_api_key && selectedProvider === settings?.provider_preference && "(Encrypted key stored)"}
              </label>
              <input 
                type="password"
                placeholder={settings?.has_api_key && selectedProvider === settings?.provider_preference ? "••••••••••••••••" : "Paste your API key here..."}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg p-3 text-white focus:ring-2 focus:ring-blue-500 outline-none transition-all"
              />
              <p className="text-xs text-slate-500 mt-2">Keys are encrypted at rest and validated immediately upon saving.</p>
            </div>
          </>
        )}

        <button 
          onClick={() => mutation.mutate({
            provider_preference: selectedProvider === "automatic" ? "automatic" : selectedProvider,
            provider_model_preference: selectedModel === "default" ? null : selectedModel,
            api_key: apiKey || null
          })}
          disabled={mutation.isPending}
          className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 rounded-lg font-medium transition-all shadow-lg shadow-blue-500/20 disabled:opacity-50"
        >
          {mutation.isPending ? "Validating & Saving..." : "Save Preferences"}
        </button>
      </div>

      <PrivacySettings />
    </div>
  );
}

function PrivacySettings() {
  const queryClient = useQueryClient();
  
  const { data: privacySettings, isLoading } = useQuery({
    queryKey: ["privacy_settings"],
    queryFn: async () => {
      const res = await fetch("http://localhost:8000/api/v1/me/settings/privacy", {
        headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
      });
      if (!res.ok) throw new Error("Failed to fetch privacy settings");
      return res.json();
    }
  });

  const toggleLeaderboard = async () => {
    try {
      await fetch("http://localhost:8000/api/v1/me/settings", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${localStorage.getItem("token")}`
        },
        body: JSON.stringify({ opt_in_leaderboard: !privacySettings?.opt_in_leaderboard })
      });
      queryClient.invalidateQueries({ queryKey: ["privacy_settings"] });
    } catch (e) {
      console.error(e);
    }
  };

  const toggleInstitutionalSharing = async () => {
    try {
      if (privacySettings?.institutional_data_sharing) {
        // Revoke
        await fetch("http://localhost:8000/api/v1/consents/institutional_data_sharing", {
          method: "DELETE",
          headers: { "Authorization": `Bearer ${localStorage.getItem("token")}` }
        });
      } else {
        // Grant
        await fetch("http://localhost:8000/api/v1/consents", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${localStorage.getItem("token")}`
          },
          body: JSON.stringify({
            consent_version: "v1.0",
            consent_text_hash: "hash_placeholder",
            purpose: "institutional_data_sharing"
          })
        });
      }
      queryClient.invalidateQueries({ queryKey: ["privacy_settings"] });
    } catch (e) {
      console.error(e);
    }
  };

  if (isLoading) return <div className="text-slate-400">Loading privacy settings...</div>;

  return (
    <div className="bg-slate-900/50 p-6 rounded-xl border border-slate-800 backdrop-blur-xl">
      <h2 className="text-xl font-semibold mb-4 text-slate-200">Privacy & Consent</h2>
      
      <div className="mb-6">
        <div className="flex items-center justify-between mb-2">
          <div>
            <h3 className="font-medium text-slate-200">College Leaderboards</h3>
            <p className="text-sm text-slate-400">Opt in to appear on anonymized and identifiable college leaderboards.</p>
          </div>
          <button 
            onClick={toggleLeaderboard}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${privacySettings?.opt_in_leaderboard ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-slate-800 text-slate-400 border border-slate-700'}`}
          >
            {privacySettings?.opt_in_leaderboard ? 'Opted In' : 'Opted Out'}
          </button>
        </div>
      </div>

      <div>
        <div className="flex items-center justify-between mb-2">
          <div>
            <h3 className="font-medium text-slate-200">Institutional Data Sharing</h3>
            <p className="text-sm text-slate-400">Allow your college placement cell to view your individual interview scores and weak areas. Revoking this will immediately hide your identifiable data from college admins.</p>
          </div>
          <button 
            onClick={toggleInstitutionalSharing}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${privacySettings?.institutional_data_sharing ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-slate-800 text-slate-400 border border-slate-700'}`}
          >
            {privacySettings?.institutional_data_sharing ? 'Granted' : 'Revoked'}
          </button>
        </div>
      </div>
    </div>
  );

