import { KeyRound, LogIn, LogOut, Radar, Sparkles, User } from "lucide-react";
import type { UserPublic } from "../types";

interface HeaderProps {
  hasCustomKeys: boolean;
  isStaticMode: boolean;
  currentUser: UserPublic | null;
  onOpenSettings: () => void;
  onOpenAuth: () => void;
  onLogout: () => void;
}

export function Header({
  hasCustomKeys,
  isStaticMode,
  currentUser,
  onOpenSettings,
  onOpenAuth,
  onLogout,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-500 text-white shadow-lg shadow-indigo-500/20">
            <Radar className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-semibold tracking-tight text-white">
                LeadForge
              </h1>
              <span className="inline-flex items-center gap-1 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-300">
                <Sparkles className="h-3 w-3" />
                4-Cycle Engine
              </span>
              {isStaticMode && (
                <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10px] font-medium text-amber-300">
                  Static Demo
                </span>
              )}
            </div>
            <p className="text-xs text-slate-400">
              Keyword Google Lead Scraper, Website Enricher &amp; MX Verifier
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {!isStaticMode &&
            (currentUser ? (
              <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900/90 px-3 py-1.5 text-xs">
                <User className="h-3.5 w-3.5 text-cyan-400" />
                <span className="font-medium text-slate-200">
                  {currentUser.name}
                  {currentUser.company ? ` (${currentUser.company})` : ""}
                </span>
                <button
                  type="button"
                  onClick={onLogout}
                  title="Sign out"
                  className="ml-1 rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-rose-300"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={onOpenAuth}
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-500/40 bg-indigo-500/15 px-3 py-2 text-xs font-medium text-indigo-200 transition hover:bg-indigo-500/25"
              >
                <LogIn className="h-3.5 w-3.5" />
                Client Sign In
              </button>
            ))}

          <button
            type="button"
            onClick={onOpenSettings}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-indigo-500/60 hover:bg-slate-800"
          >
            <KeyRound className="h-3.5 w-3.5 text-indigo-400" />
            <span>API Keys</span>
            <span
              className={`h-2 w-2 rounded-full ${
                hasCustomKeys ? "bg-emerald-400" : "bg-slate-500"
              }`}
            />
          </button>
        </div>
      </div>
    </header>
  );
}
