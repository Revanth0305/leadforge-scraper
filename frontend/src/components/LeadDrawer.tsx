import { useState } from "react";
import { Check, Copy, ExternalLink, Globe, Mail, MapPin, Phone, Tag, X } from "lucide-react";
import type { LeadRecord } from "../types";

interface LeadDrawerProps {
  lead: LeadRecord | null;
  onClose: () => void;
}

export function LeadDrawer({ lead, onClose }: LeadDrawerProps) {
  const [copied, setCopied] = useState<string>("");

  if (!lead) return null;

  const copyText = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(text);
    setTimeout(() => setCopied(""), 1500);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-md flex-col border-l border-slate-800 bg-slate-900 shadow-2xl">
        <div className="flex items-start justify-between border-b border-slate-800 p-5">
          <div>
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="rounded bg-indigo-500/15 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-indigo-300">
                {lead.category || "Lead Profile"}
              </span>
              {lead.scale_signal && (
                <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
                  {lead.scale_signal}
                </span>
              )}
            </div>
            <h3 className="mt-1.5 text-lg font-semibold text-white">
              {lead.business_name}
            </h3>
            <p className="text-xs text-slate-400">
              Lead Score: <strong className="text-emerald-300">{lead.score}/100</strong> •{" "}
              Provider: {lead.provider}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5 text-sm">
          {lead.summary && (
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 text-xs leading-relaxed text-slate-300">
              {lead.summary}
            </div>
          )}

          {(lead.matched_brands.length > 0 || lead.matched_verticals.length > 0) && (
            <div className="space-y-2">
              <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                <Tag className="h-3.5 w-3.5 text-indigo-400" />
                Trade & Brand Intelligence
              </h4>
              {lead.matched_brands.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {lead.matched_brands.map((brand) => (
                    <span
                      key={brand}
                      className="rounded-md border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-200"
                    >
                      {brand}
                    </span>
                  ))}
                </div>
              )}
              {lead.matched_verticals.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {lead.matched_verticals.map((vert) => (
                    <span
                      key={vert}
                      className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-[11px] font-medium text-cyan-200"
                    >
                      {vert}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}

          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Emails ({lead.emails.length})
            </h4>
            {lead.emails.length === 0 ? (
              <p className="text-xs text-slate-500">No email addresses discovered.</p>
            ) : (
              <div className="space-y-1.5">
                {lead.emails.map((email) => (
                  <div
                    key={email}
                    className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs"
                  >
                    <span className="flex items-center gap-2 text-slate-200">
                      <Mail className="h-3.5 w-3.5 text-cyan-400" />
                      {email}
                    </span>
                    <button
                      type="button"
                      onClick={() => copyText(email)}
                      className="text-slate-400 hover:text-white"
                    >
                      {copied === email ? (
                        <Check className="h-3.5 w-3.5 text-emerald-400" />
                      ) : (
                        <Copy className="h-3.5 w-3.5" />
                      )}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Phones ({lead.phones.length})
            </h4>
            {lead.phones.length === 0 ? (
              <p className="text-xs text-slate-500">No phone numbers discovered.</p>
            ) : (
              <div className="space-y-1.5">
                {lead.phones.map((phone) => (
                  <div
                    key={phone}
                    className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs"
                  >
                    <span className="flex items-center gap-2 text-slate-200">
                      <Phone className="h-3.5 w-3.5 text-indigo-400" />
                      {phone}
                    </span>
                    <button
                      type="button"
                      onClick={() => copyText(phone)}
                      className="text-slate-400 hover:text-white"
                    >
                      {copied === phone ? (
                        <Check className="h-3.5 w-3.5 text-emerald-400" />
                      ) : (
                        <Copy className="h-3.5 w-3.5" />
                      )}
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="space-y-2 text-xs">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Company Details
            </h4>
            {lead.website && (
              <a
                href={lead.website}
                target="_blank"
                rel="noreferrer"
                className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-indigo-300 hover:border-indigo-500/50"
              >
                <span className="flex items-center gap-2 truncate">
                  <Globe className="h-3.5 w-3.5 shrink-0" />
                  {lead.website}
                </span>
                <ExternalLink className="h-3.5 w-3.5 shrink-0" />
              </a>
            )}
            {lead.trade_hub && (
              <div className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-cyan-200">
                <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                <span>Trade Hub: {lead.trade_hub}</span>
              </div>
            )}
            {lead.address && (
              <div className="flex items-start gap-2 rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-slate-300">
                <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" />
                <span>{lead.address}</span>
              </div>
            )}
            {lead.source_query && (
              <div className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-slate-400">
                Source query: <span className="text-slate-200">{lead.source_query}</span>
              </div>
            )}
          </div>

          {Object.keys(lead.social_links).length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Social Profiles
              </h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(lead.social_links).map(([platform, url]) => (
                  <a
                    key={platform}
                    href={url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs capitalize text-slate-200 hover:border-indigo-500/50"
                  >
                    {platform}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
