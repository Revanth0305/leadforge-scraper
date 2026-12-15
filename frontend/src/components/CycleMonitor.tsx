import { CheckCircle2, CircleDot, Loader2, Terminal, XCircle } from "lucide-react";
import type { CampaignStatus, CycleEvent } from "../types";

interface CycleMonitorProps {
  campaignName?: string;
  status?: CampaignStatus;
  events: CycleEvent[];
}

const CYCLES = [
  { cycle: 1, title: "Query Matrix", desc: "Keywords × Locations" },
  { cycle: 2, title: "Google Discovery", desc: "SERP / Places Hits" },
  { cycle: 3, title: "Web Enrichment", desc: "Emails & Socials" },
  { cycle: 4, title: "MX & Scoring", desc: "Verify & Deduplicate" },
];

export function CycleMonitor({ campaignName, status, events }: CycleMonitorProps) {
  const latest = events[events.length - 1];
  const progress = latest?.progress ?? 0;

  const getCycleState = (cycleNum: number) => {
    const cycleEvents = events.filter((e) => e.cycle === cycleNum);
    if (cycleEvents.some((e) => e.status === "error")) return "error";
    if (cycleEvents.some((e) => e.status === "done")) return "done";
    if (cycleEvents.some((e) => e.status === "running")) return "running";
    return "idle";
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-xl">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">
              Live Cycle Monitor
              {campaignName ? ` — ${campaignName}` : ""}
            </h2>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Real-time breakdown of each scraping and enrichment cycle
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-indigo-300">{progress}%</span>
          {status && (
            <span
              className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
                status === "completed"
                  ? "bg-emerald-500/15 text-emerald-300"
                  : status === "failed"
                  ? "bg-rose-500/15 text-rose-300"
                  : "bg-indigo-500/15 text-indigo-300"
              }`}
            >
              {status}
            </span>
          )}
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mb-4 h-2 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-cyan-400 to-emerald-400 transition-all duration-300"
          style={{ width: `${progress}%` }}
        />
      </div>

      {/* 4-Cycle Stepper */}
      <div className="mb-4 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
        {CYCLES.map((c) => {
          const state = getCycleState(c.cycle);
          return (
            <div
              key={c.cycle}
              className={`rounded-xl border p-3 transition ${
                state === "done"
                  ? "border-emerald-500/30 bg-emerald-500/5"
                  : state === "running"
                  ? "border-indigo-500/50 bg-indigo-500/10"
                  : state === "error"
                  ? "border-rose-500/40 bg-rose-500/10"
                  : "border-slate-800 bg-slate-950/50"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Cycle {c.cycle}
                </span>
                {state === "done" ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : state === "running" ? (
                  <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
                ) : state === "error" ? (
                  <XCircle className="h-4 w-4 text-rose-400" />
                ) : (
                  <CircleDot className="h-4 w-4 text-slate-600" />
                )}
              </div>
              <div className="mt-1 text-xs font-semibold text-white">{c.title}</div>
              <div className="text-[11px] text-slate-400">{c.desc}</div>
            </div>
          );
        })}
      </div>

      {/* Live Cycle Event Feed */}
      <div className="max-h-44 space-y-1.5 overflow-y-auto rounded-xl border border-slate-800/80 bg-slate-950 p-3 font-mono text-xs">
        {events.length === 0 ? (
          <div className="py-4 text-center text-slate-500">
            Launch a campaign on the left to watch every cycle report live here.
          </div>
        ) : (
          events.map((ev, idx) => (
            <div key={idx} className="flex items-start gap-2.5 leading-relaxed">
              <span className="shrink-0 text-slate-500">
                {new Date(ev.timestamp).toLocaleTimeString([], {
                  hour: "2-digit",
                  minute: "2-digit",
                  second: "2-digit",
                })}
              </span>
              <span
                className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                  ev.status === "error"
                    ? "bg-rose-500/20 text-rose-300"
                    : ev.status === "done"
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "bg-indigo-500/20 text-indigo-300"
                }`}
              >
                C{ev.cycle}:{ev.stage}
              </span>
              <span className="text-slate-200">{ev.message}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
