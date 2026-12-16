import { useState } from "react";
import { KeyRound, Server, X } from "lucide-react";
import { getBackendBaseUrl, setBackendBaseUrl } from "../api";
import type { RuntimeApiKeys } from "../types";

interface SettingsModalProps {
  open: boolean;
  apiKeys: RuntimeApiKeys;
  onSave: (keys: RuntimeApiKeys) => void;
  onClose: () => void;
}

export function SettingsModal({ open, apiKeys, onSave, onClose }: SettingsModalProps) {
  const [draft, setDraft] = useState<RuntimeApiKeys>(apiKeys);
  const [backendUrl, setBackendUrl] = useState<string>(getBackendBaseUrl);

  if (!open) return null;

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setBackendBaseUrl(backendUrl);
    onSave(draft);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-indigo-400" />
            <h3 className="text-base font-semibold text-white">
              API Keys &amp; Backend Connection
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mb-4 text-xs leading-relaxed text-slate-400">
          Keys entered here are stored in your browser&apos;s local storage and passed
          per campaign run. Leave blank to use <strong className="text-slate-200">Showcase Demo Mode</strong> or server <code className="text-indigo-300">.env</code> defaults.
        </p>

        <form onSubmit={handleSave} className="space-y-3.5">
          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs font-medium text-slate-300">
              <Server className="h-3.5 w-3.5 text-cyan-400" />
              Backend API URL <span className="text-slate-500">(required when hosted on Netlify)</span>
            </label>
            <input
              type="url"
              value={backendUrl}
              onChange={(e) => setBackendUrl(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
              placeholder="https://your-leadforge-backend.onrender.com (blank = local /api)"
            />
          </div>

          <div>
            <label className="mb-1 flex items-center justify-between text-xs font-medium text-slate-300">
              <span>Serper.dev API Key <span className="text-emerald-300">(Recommended — 2,500 Free)</span></span>
              <a
                href="https://serper.dev"
                target="_blank"
                rel="noreferrer"
                className="text-[11px] text-indigo-400 underline hover:text-indigo-300"
              >
                Get free key
              </a>
            </label>
            <input
              type="password"
              value={draft.serper_api_key}
              onChange={(e) => setDraft({ ...draft, serper_api_key: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
              placeholder="serper_..."
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Google Places API (New) Key
            </label>
            <input
              type="password"
              value={draft.google_places_api_key}
              onChange={(e) =>
                setDraft({ ...draft, google_places_api_key: e.target.value })
              }
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
              placeholder="AIza..."
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Google CSE API Key
              </label>
              <input
                type="password"
                value={draft.google_cse_api_key}
                onChange={(e) =>
                  setDraft({ ...draft, google_cse_api_key: e.target.value })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                placeholder="AIza..."
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-300">
                Google CSE Engine ID (cx)
              </label>
              <input
                type="text"
                value={draft.google_cse_cx}
                onChange={(e) =>
                  setDraft({ ...draft, google_cse_cx: e.target.value })
                }
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
                placeholder="0123456789abcdef..."
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              SerpAPI Key
            </label>
            <input
              type="password"
              value={draft.serpapi_key}
              onChange={(e) => setDraft({ ...draft, serpapi_key: e.target.value })}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
              placeholder="serpapi_..."
            />
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-700 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              Save Settings
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
