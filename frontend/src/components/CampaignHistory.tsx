import { History, Trash2 } from "lucide-react";
import type { CampaignSummary } from "../types";

interface CampaignHistoryProps {
  campaigns: CampaignSummary[];
  activeId?: string;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export function CampaignHistory({
  campaigns,
  activeId,
  onSelect,
  onDelete,
}: CampaignHistoryProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 shadow-xl">
      <div className="mb-3 flex items-center gap-2">
        <History className="h-4 w-4 text-slate-400" />
        <h2 className="text-sm font-semibold text-white">Recent Campaigns</h2>
      </div>

      {campaigns.length === 0 ? (
        <p className="py-4 text-center text-xs text-slate-500">
          No saved runs yet.
        </p>
      ) : (
        <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
          {campaigns.map((c) => {
            const isActive = c.id === activeId;
            return (
              <div
                key={c.id}
                onClick={() => onSelect(c.id)}
                className={`group flex cursor-pointer items-center justify-between rounded-xl border p-3 transition ${
                  isActive
                    ? "border-indigo-500/60 bg-indigo-500/10"
                    : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                }`}
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-white">
                    {c.name}
                  </div>
                  <div className="mt-0.5 flex items-center gap-2 text-[11px] text-slate-400">
                    <span>{c.total_leads} leads</span>
                    <span>•</span>
                    <span>{c.emails_found} emails</span>
                    <span>•</span>
                    <span className="uppercase">{c.provider}</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(c.id);
                  }}
                  title="Delete campaign"
                  className="rounded-md p-1.5 text-slate-500 opacity-0 transition hover:bg-rose-500/15 hover:text-rose-300 group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
