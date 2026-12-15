import { useMemo, useState } from "react";
import {
  CheckCircle2,
  Download,
  ExternalLink,
  Mail,
  MapPin,
  Phone,
  Search,
  ShieldAlert,
  Star,
} from "lucide-react";
import { api } from "../api";
import type { LeadRecord } from "../types";

interface LeadsTableProps {
  campaignId?: string;
  leads: LeadRecord[];
  onSelectLead: (lead: LeadRecord) => void;
}

export function LeadsTable({ campaignId, leads, onSelectLead }: LeadsTableProps) {
  const [search, setSearch] = useState("");
  const [onlyEmail, setOnlyEmail] = useState(false);
  const [onlyMx, setOnlyMx] = useState(false);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return leads.filter((lead) => {
      if (onlyEmail && !lead.primary_email) return false;
      if (onlyMx && lead.email_status !== "verified_mx") return false;
      if (!q) return true;
      return (
        lead.business_name.toLowerCase().includes(q) ||
        lead.domain.toLowerCase().includes(q) ||
        lead.primary_email.toLowerCase().includes(q) ||
        lead.category.toLowerCase().includes(q) ||
        lead.trade_hub.toLowerCase().includes(q) ||
        lead.matched_brands.some((b) => b.toLowerCase().includes(q)) ||
        lead.address.toLowerCase().includes(q)
      );
    });
  }, [leads, search, onlyEmail, onlyMx]);

  const emailCount = leads.filter((l) => Boolean(l.primary_email)).length;
  const mxCount = leads.filter((l) => l.email_status === "verified_mx").length;
  const enterpriseCount = leads.filter((l) =>
    l.scale_signal.includes("15 Cr+")
  ).length;

  return (
    <div className="space-y-4">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Unique Leads</div>
          <div className="mt-1 text-2xl font-bold text-white">{leads.length}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Emails Found</div>
          <div className="mt-1 text-2xl font-bold text-cyan-300">{emailCount}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">MX Verified</div>
          <div className="mt-1 text-2xl font-bold text-emerald-300">{mxCount}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">₹15 Cr+ Proxy</div>
          <div className="mt-1 text-2xl font-bold text-amber-300">{enterpriseCount}</div>
        </div>
      </div>

      {/* Table Container */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 shadow-xl">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 p-4">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by showroom, hub, brand, email, or city..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 py-2 pl-9 pr-3 text-xs text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={onlyEmail}
                onChange={(e) => setOnlyEmail(e.target.checked)}
                className="accent-indigo-500"
              />
              Has Email
            </label>
            <label className="flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={onlyMx}
                onChange={(e) => setOnlyMx(e.target.checked)}
                className="accent-indigo-500"
              />
              MX Verified
            </label>

            {campaignId && leads.length > 0 && (
              <>
                <button
                  type="button"
                  onClick={() => api.triggerExport(campaignId, "csv")}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5 text-xs font-medium text-emerald-300 transition hover:bg-emerald-500/20"
                >
                  <Download className="h-3.5 w-3.5" />
                  Excel / CSV
                </button>
                <button
                  type="button"
                  onClick={() => api.triggerExport(campaignId, "json")}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
                >
                  <Download className="h-3.5 w-3.5" />
                  JSON
                </button>
              </>
            )}
          </div>
        </div>

        {filtered.length === 0 ? (
          <div className="py-12 text-center text-sm text-slate-500">
            {leads.length === 0
              ? "No leads captured yet. Run a campaign to populate this workspace."
              : "No leads match your current filter."}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="px-4 py-3 font-medium">Showroom / Business</th>
                  <th className="px-4 py-3 font-medium">Hub & Signals</th>
                  <th className="px-4 py-3 font-medium">Primary Email</th>
                  <th className="px-4 py-3 font-medium">Phone</th>
                  <th className="px-4 py-3 font-medium">Rating</th>
                  <th className="px-4 py-3 font-medium">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {filtered.map((lead) => (
                  <tr
                    key={lead.id}
                    onClick={() => onSelectLead(lead)}
                    className="cursor-pointer transition hover:bg-slate-800/40"
                  >
                    <td className="px-4 py-3">
                      <div className="font-semibold text-white">
                        {lead.business_name}
                      </div>
                      <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                        <span>{lead.category || "Business"}</span>
                        {lead.website && (
                          <a
                            href={lead.website}
                            target="_blank"
                            rel="noreferrer"
                            onClick={(e) => e.stopPropagation()}
                            className="inline-flex items-center gap-0.5 text-indigo-400 hover:underline"
                          >
                            {lead.domain || "website"}
                            <ExternalLink className="h-2.5 w-2.5" />
                          </a>
                        )}
                      </div>
                    </td>

                    <td className="px-4 py-3">
                      <div className="flex flex-col gap-1">
                        {lead.trade_hub && (
                          <span className="inline-flex items-center gap-1 text-[11px] text-slate-300">
                            <MapPin className="h-3 w-3 text-cyan-400" />
                            {lead.trade_hub}
                          </span>
                        )}
                        <div className="flex flex-wrap gap-1">
                          {lead.scale_signal.includes("15 Cr+") && (
                            <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-medium text-amber-300">
                              ₹15 Cr+ Proxy
                            </span>
                          )}
                          {lead.matched_brands.slice(0, 2).map((b) => (
                            <span
                              key={b}
                              className="rounded bg-indigo-500/15 px-1.5 py-0.5 text-[10px] font-medium text-indigo-300"
                            >
                              {b}
                            </span>
                          ))}
                        </div>
                      </div>
                    </td>

                    <td className="px-4 py-3">
                      {lead.primary_email ? (
                        <div className="flex items-center gap-1.5">
                          <Mail className="h-3.5 w-3.5 text-cyan-400" />
                          <span className="text-slate-200">{lead.primary_email}</span>
                          {lead.email_status === "verified_mx" ? (
                            <span
                              title="DNS MX Verified"
                              className="inline-flex items-center gap-0.5 rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] font-medium text-emerald-300"
                            >
                              <CheckCircle2 className="h-2.5 w-2.5" />
                              MX
                            </span>
                          ) : lead.email_status === "no_mx" ? (
                            <span
                              title="No MX record found"
                              className="inline-flex items-center gap-0.5 rounded bg-rose-500/15 px-1.5 py-0.5 text-[10px] font-medium text-rose-300"
                            >
                              <ShieldAlert className="h-2.5 w-2.5" />
                              No MX
                            </span>
                          ) : null}
                        </div>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>

                    <td className="px-4 py-3 text-slate-300">
                      {lead.primary_phone ? (
                        <span className="inline-flex items-center gap-1">
                          <Phone className="h-3 w-3 text-slate-500" />
                          {lead.primary_phone}
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>

                    <td className="px-4 py-3 text-slate-300">
                      {lead.rating !== null ? (
                        <span className="inline-flex items-center gap-1">
                          <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
                          {lead.rating.toFixed(1)}
                          {lead.review_count ? (
                            <span className="text-slate-500">
                              ({lead.review_count})
                            </span>
                          ) : null}
                        </span>
                      ) : (
                        <span className="text-slate-500">—</span>
                      )}
                    </td>

                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-14 overflow-hidden rounded-full bg-slate-800">
                          <div
                            className={`h-full rounded-full ${
                              lead.score >= 80
                                ? "bg-emerald-400"
                                : lead.score >= 50
                                ? "bg-indigo-400"
                                : "bg-amber-400"
                            }`}
                            style={{ width: `${lead.score}%` }}
                          />
                        </div>
                        <span className="font-semibold text-slate-200">
                          {lead.score}
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
