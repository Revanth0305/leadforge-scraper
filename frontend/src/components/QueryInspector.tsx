import { useMemo, useState } from "react";
import { ChevronDown, ChevronUp, Compass, ExternalLink, Search } from "lucide-react";
import type { QueryDetailItem } from "../types";

interface QueryInspectorProps {
  queries: QueryDetailItem[];
  scaleProxies: string[];
  hubCount: number;
  cityCount: number;
  isFromRun: boolean;
}

export function QueryInspector({
  queries,
  scaleProxies,
  hubCount,
  cityCount,
  isFromRun,
}: QueryInspectorProps) {
  const [expanded, setExpanded] = useState(false);
  const [filter, setFilter] = useState("");

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return queries;
    return queries.filter(
      (item) =>
        item.query.toLowerCase().includes(q) ||
        item.location.toLowerCase().includes(q) ||
        item.keyword.toLowerCase().includes(q) ||
        item.modifier.toLowerCase().includes(q)
    );
  }, [queries, filter]);

  const adaptiveCount = queries.filter((q) =>
    q.modifier.startsWith("Adaptive")
  ).length;

  if (queries.length === 0 && scaleProxies.length === 0) {
    return null;
  }

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 shadow-xl">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center justify-between gap-3 px-5 py-3.5 text-left transition hover:bg-slate-800/30"
      >
        <div className="flex flex-wrap items-center gap-2.5">
          <Compass className="h-4 w-4 text-indigo-400" />
          <span className="text-xs font-semibold text-white">
            Generated Search Sentences &amp; Proxy Keywords
          </span>
          <span className="rounded-full bg-indigo-500/15 px-2 py-0.5 text-[11px] font-semibold text-indigo-300">
            {queries.length} sentences
          </span>
          {adaptiveCount > 0 && (
            <span className="rounded-full bg-fuchsia-500/15 px-2 py-0.5 text-[11px] font-semibold text-fuchsia-300">
              {adaptiveCount} adaptive Wave 2
            </span>
          )}
          {cityCount > 0 && (
            <span className="rounded-full bg-cyan-500/10 px-2 py-0.5 text-[11px] text-cyan-300">
              {cityCount} cities
            </span>
          )}
          {hubCount > 0 && (
            <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] text-emerald-300">
              {hubCount} hubs
            </span>
          )}
          {scaleProxies.length > 0 && (
            <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-300">
              {scaleProxies.length} scale proxies
            </span>
          )}
          <span className="text-[11px] text-slate-500">
            {isFromRun ? "(Used in selected run)" : "(Live preview)"}
          </span>
        </div>

        <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-300">
          {expanded ? "Hide" : "Inspect"}
          {expanded ? (
            <ChevronUp className="h-4 w-4" />
          ) : (
            <ChevronDown className="h-4 w-4" />
          )}
        </span>
      </button>

      {expanded && (
        <div className="space-y-3 border-t border-slate-800 p-4">
          {scaleProxies.length > 0 && (
            <div>
              <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Active Scale / Turnover Proxy Keywords ({scaleProxies.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {scaleProxies.map((proxy) => (
                  <span
                    key={proxy}
                    className="rounded-md border border-amber-500/25 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-200"
                  >
                    {proxy}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter sentences by city, hub, brand, or vertical..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 py-2 pl-8 pr-3 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="max-h-60 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 border-b border-slate-800 bg-slate-900 text-[10px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-3 py-2">#</th>
                  <th className="px-3 py-2">Vertical</th>
                  <th className="px-3 py-2">City / Hub</th>
                  <th className="px-3 py-2">Brand / Proxy</th>
                  <th className="px-3 py-2">Search Sentence Pushed to Google</th>
                  <th className="px-3 py-2 text-right">Maps</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {filtered.map((item, idx) => (
                  <tr key={`${item.query}-${idx}`} className="hover:bg-slate-900/60">
                    <td className="px-3 py-2 text-slate-500">{idx + 1}</td>
                    <td className="px-3 py-2 text-cyan-300">{item.keyword}</td>
                    <td className="px-3 py-2 text-slate-300">{item.location || "—"}</td>
                    <td className="px-3 py-2">
                      <span
                        className={
                          item.modifier.startsWith("Adaptive")
                            ? "rounded bg-fuchsia-500/15 px-1.5 py-0.5 text-[10px] font-medium text-fuchsia-300"
                            : "text-amber-300"
                        }
                      >
                        {item.modifier || "—"}
                      </span>
                    </td>
                    <td className="px-3 py-2 font-mono text-[11px] text-slate-100">
                      {item.query}
                    </td>
                    <td className="px-3 py-2 text-right">
                      <a
                        href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                          item.query
                        )}`}
                        target="_blank"
                        rel="noreferrer"
                        title="Open this query directly in Google Maps"
                        className="inline-flex items-center gap-1 rounded border border-slate-700 bg-slate-900 px-2 py-0.5 text-[10px] text-cyan-300 hover:border-cyan-500/50"
                      >
                        Open
                        <ExternalLink className="h-2.5 w-2.5" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
