"use client";

import {
  Check,
  Copy,
  FileText,
  Filter,
  Globe,
  Loader2,
  Lock,
  Mail,
  Network,
  Search,
  Server,
  Shield,
  Sparkles,
  User,
  X,
} from "lucide-react";
import { useMemo, useState } from "react";
import type { OsintModule, SearchMeta } from "@/lib/types";

const ICONS: Record<string, typeof Globe> = {
  subdomains: Globe,
  dns: Globe,
  whois: FileText,
  mx: Mail,
  ns: Server,
  txt: FileText,
  cname: Network,
  ipinfo: Network,
  asn: Shield,
  http: Globe,
  ssl: Lock,
  geo: Network,
  rdap: FileText,
  ptr: Globe,
  profiles: User,
  parse: Search,
  identity: Mail,
  gravatar: User,
  ai: Sparkles,
};

function Badge({ children, tone = "mute" }: { children: React.ReactNode; tone?: "mute" | "ok" | "err" | "warn" }) {
  const cls =
    tone === "ok"
      ? "bg-[var(--accent-soft)] text-[var(--accent)]"
      : tone === "err"
        ? "bg-[color-mix(in_srgb,var(--color-error)_15%,transparent)] text-err"
        : tone === "warn"
          ? "bg-[color-mix(in_srgb,var(--color-warn)_15%,transparent)] text-warn"
          : "bg-secondary text-ink-2";
  return <span className={`inline-flex items-center gap-1.5 rounded-pill px-2.5 py-0.5 text-[11px] font-medium ${cls}`}>{children}</span>;
}

function statusClass(status: OsintModule["status"]) {
  if (status === "done") return "text-[var(--accent)]";
  if (status === "error") return "text-err";
  if (status === "empty") return "text-warn";
  return "text-mute";
}

function statusLabel(status: OsintModule["status"]) {
  if (status === "running") return "Searching…";
  if (status === "done") return "Done";
  if (status === "empty") return "Empty";
  return "Error";
}

function Kv({ label, value }: { label: string; value: unknown }) {
  if (value === null || value === undefined || value === "") return null;
  const text = Array.isArray(value) ? value.join(", ") : String(value);
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-rule py-2 last:border-0">
      <span className="text-[13px] text-mute">{label}</span>
      <span className="text-right text-[13px] text-ink">{text}</span>
    </div>
  );
}

function SubdomainsBlock({ data, count }: { data: Record<string, unknown>; count: number }) {
  const [filter, setFilter] = useState("");
  const items = (data.items as Array<{ host: string; ip?: string | null; status: string }>) || [];
  const visible = items.filter((i) => i.host.toLowerCase().includes(filter.toLowerCase()));

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-[14px] font-medium text-ink">Discovered subdomains</div>
          <div className="text-[12px] text-mute">{count} subdomains found</div>
        </div>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Filter size={13} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-mute" />
            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Filter subdomains..."
              className="h-9 w-[220px] rounded-pill bg-secondary pl-8 pr-3 text-[12px] text-ink outline outline-2 outline-transparent outline-offset-[-3px] placeholder:text-mute focus-visible:outline-[var(--color-focus)]"
            />
          </div>
          <button
            type="button"
            className="flex h-9 items-center gap-1.5 rounded-pill bg-secondary px-3 text-[12px] text-ink"
            onClick={() => navigator.clipboard.writeText(visible.map((i) => i.host).join("\n"))}
          >
            <Copy size={13} />
            Copy all
          </button>
        </div>
      </div>
      <div className="max-h-[320px] space-y-1.5 overflow-y-auto no-scrollbar pr-1">
        {visible.map((item) => (
          <div
            key={item.host}
            className="flex items-center justify-between gap-3 rounded-card bg-secondary px-4 py-3"
          >
            <span className="truncate text-[13px] text-ink">{item.host}</span>
            <div className="flex shrink-0 items-center gap-3">
              <span className="text-[12px] text-mute">{item.ip || "—"}</span>
              <Badge tone={item.status === "Active" ? "ok" : "warn"}>
                {item.status === "Active" && (
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)]" />
                )}
                {item.status}
              </Badge>
            </div>
          </div>
        ))}
        {visible.length === 0 && <div className="py-6 text-center text-[13px] text-mute">Nothing found</div>}
      </div>
    </div>
  );
}

function ModuleBody({ mod }: { mod: OsintModule }) {
  const data = (mod.data || {}) as Record<string, unknown>;

  if (mod.status === "running") {
    return (
      <div className="flex items-center gap-2 py-3 text-[13px] text-mute">
        <Loader2 size={14} className="pulse-soft" />
        Collecting data…
      </div>
    );
  }
  if (mod.status === "error") {
    return <div className="py-3 text-[13px] text-err">{String(data.error || "Source unavailable")}</div>;
  }

  if (mod.id === "identity") {
    const label = String(data.validity || (data.valid ? "Valid" : "Invalid"));
    const tone = data.valid ? "ok" : label === "Unconfirmed" ? "warn" : "err";
    return (
      <div className="space-y-2">
        <div className="flex items-center justify-between gap-3 rounded-card bg-secondary px-4 py-3">
          <span className="truncate text-[13px] text-ink">{String(data.email || "")}</span>
          <Badge tone={tone}>
            {data.valid ? <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)]" /> : null}
            {label}
          </Badge>
        </div>
        <Kv label="Format" value={data.format_valid ? "valid" : "invalid"} />
        <Kv label="Domain MX" value={data.mx_valid ? "yes" : "no"} />
        <Kv label="SMTP" value={data.mailbox} />
        <Kv label="SMTP code" value={data.smtp_code} />
        <Kv label="Catch-all" value={data.catch_all ? "yes" : "no"} />
        {data.reason ? <Kv label="Reason" value={data.reason} /> : null}
        <Kv label="Local part" value={data.local_part} />
        <Kv label="Domain" value={data.domain} />
      </div>
    );
  }

  if (mod.id === "subdomains") return <SubdomainsBlock data={data} count={mod.count} />;

  if (mod.id === "profiles") {
    const items = (data.items as Array<{ site: string; url: string; status: string }>) || [];
    return (
      <div className="max-h-[280px] space-y-1.5 overflow-y-auto no-scrollbar">
        {items.map((item) => (
          <a
            key={item.site}
            href={item.url}
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between gap-3 rounded-card bg-secondary px-4 py-3"
          >
            <span className="text-[13px] text-ink">{item.site}</span>
            <Badge tone={item.status === "Active" ? "ok" : "warn"}>
              {item.status === "Active" && <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)]" />}
              {item.status}
            </Badge>
          </a>
        ))}
      </div>
    );
  }

  if (mod.id === "dns") {
    const ipv4 = (data.ipv4 as string[]) || [];
    const ipv6 = (data.ipv6 as string[]) || [];
    return (
      <div className="space-y-2">
        {ipv4.map((ip) => (
          <div key={ip} className="flex items-center justify-between rounded-card bg-secondary px-4 py-3">
            <span className="text-[13px]">{ip}</span>
            <div className="flex items-center gap-2">
              <Badge>IPv4</Badge>
              <Badge tone="ok">Resolved</Badge>
            </div>
          </div>
        ))}
        {ipv6.map((ip) => (
          <div key={ip} className="flex items-center justify-between rounded-card bg-secondary px-4 py-3">
            <span className="break-all text-[13px]">{ip}</span>
            <div className="flex items-center gap-2">
              <Badge>IPv6</Badge>
              <Badge tone="ok">Resolved</Badge>
            </div>
          </div>
        ))}
        {ipv4.length + ipv6.length === 0 && <div className="text-[13px] text-mute">No records found</div>}
      </div>
    );
  }

  if (mod.id === "whois") {
    return (
      <div>
        <Kv label="Registrar" value={data.registrar} />
        <Kv label="Created" value={data.created} />
        <Kv label="Expiration date" value={data.expires} />
        <Kv label="Domain status" value={data.status} />
        <Kv label="Source" value={data.source} />
      </div>
    );
  }

  if (mod.id === "ai") {
    const facts = (data.facts as string[]) || [];
    const gaps = (data.gaps as string[]) || [];
    return (
      <div className="space-y-3 text-[13px] leading-relaxed">
        <p className="text-ink">{String(data.summary || "")}</p>
        <ul className="space-y-1.5">
          {facts.map((f) => (
            <li key={f} className="text-ink">
              • {f}
            </li>
          ))}
        </ul>
        {gaps.length > 0 && (
          <div className="text-mute">
            <div className="mb-1 text-[12px] text-mute">Gaps</div>
            {gaps.map((g) => (
              <div key={g}>{g}</div>
            ))}
          </div>
        )}
        <p className="text-[12px] text-mute">{String(data.disclaimer || "")}</p>
      </div>
    );
  }

  if (Array.isArray(data.items)) {
    const items = data.items as unknown[];
    return (
      <div className="max-h-[240px] space-y-1.5 overflow-y-auto no-scrollbar">
        {items.map((item, idx) => (
          <div key={idx} className="rounded-card bg-secondary px-4 py-3 text-[13px]">
            {typeof item === "string" ? (
              item
            ) : (
              <pre className="whitespace-pre-wrap break-all font-sans text-[12px] text-ink/90">
                {JSON.stringify(item, null, 2)}
              </pre>
            )}
          </div>
        ))}
        {items.length === 0 && <div className="text-[13px] text-mute">No data</div>}
      </div>
    );
  }

  return (
    <div className="max-h-[240px] overflow-y-auto no-scrollbar">
      {Object.entries(data).map(([k, v]) => (
        <Kv key={k} label={k} value={typeof v === "object" ? JSON.stringify(v) : v} />
      ))}
    </div>
  );
}

function ModuleCard({ mod, defaultOpen, nested }: { mod: OsintModule; defaultOpen: boolean; nested?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  const Icon = ICONS[mod.id] || Globe;

  return (
    <section className={`overflow-hidden ${nested ? "bg-transparent" : "rounded-card bg-card"}`}>
      <button type="button" onClick={() => setOpen((v) => !v)} className="flex w-full items-center gap-3 px-4 py-3.5">
        <Icon size={16} className="shrink-0 text-ink" />
        <div className="flex-1 text-left text-[14px] font-medium">{mod.title}</div>
        <span
          className={`rounded-pill px-2.5 py-0.5 text-[11px] ${
            mod.count > 0 ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "bg-secondary text-mute"
          }`}
        >
          {mod.count}
        </span>
        <span className={`min-w-[88px] text-right text-[12px] ${statusClass(mod.status)}`}>{statusLabel(mod.status)}</span>
      </button>
      {open && (
        <div className="border-t border-rule px-4 py-4">
          <ModuleBody mod={mod} />
        </div>
      )}
    </section>
  );
}

export function ResultsView({
  meta,
  modules,
  recordCount,
  running,
  onClose,
  onCopy,
  onNew,
}: {
  meta: SearchMeta;
  modules: OsintModule[];
  recordCount: number;
  running: boolean;
  onClose: () => void;
  onCopy: () => void;
  onNew: () => void;
}) {
  const grouped = useMemo(() => modules, [modules]);

  return (
    <div className="mx-auto w-full max-w-[760px] px-4 pb-16 fade-up">
      <div className="mb-3 flex items-start gap-3 rounded-card bg-card px-4 py-4">
        <Globe size={18} className="mt-0.5 shrink-0 text-ink" />
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="truncate text-[15px] font-medium">
              Investigating {meta.type_label}: {meta.query}
            </span>
            {running ? <Loader2 size={16} className="text-mute pulse-soft" /> : <Check size={16} className="text-[var(--accent)]" />}
          </div>
          <div className="mt-0.5 text-[13px] text-mute">{recordCount} records found</div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="flex h-8 w-8 items-center justify-center rounded-pill text-mute transition-[color] duration-short ease-out hover:text-ink"
          aria-label="Close results"
        >
          <X size={18} />
        </button>
      </div>

      {meta.query_type === "domain" ? (
        <section className="mb-3 overflow-hidden rounded-card bg-card">
          <div className="flex items-center gap-3 px-4 py-3.5">
            <Globe size={16} className="shrink-0 text-ink" />
            <div className="flex-1 text-[14px] font-medium">Domain OSINT</div>
            <span className="rounded-pill bg-[var(--accent-soft)] px-2.5 py-0.5 text-[11px] text-[var(--accent)]">{recordCount}</span>
            <span className={`text-[12px] ${running ? "text-mute" : "text-[var(--accent)]"}`}>
              {running ? "Searching…" : "Done"}
            </span>
          </div>
          <div className="space-y-3 px-3 pb-3">
            {grouped.map((mod) => (
              <ModuleCard
                key={mod.id}
                mod={mod}
                nested
                defaultOpen={["subdomains", "dns", "whois", "ai"].includes(mod.id)}
              />
            ))}
          </div>
        </section>
      ) : (
        <div className="space-y-3">
          {grouped.map((mod) => (
            <ModuleCard
              key={mod.id}
              mod={mod}
              defaultOpen={["subdomains", "dns", "whois", "ai", "profiles", "parse", "identity"].includes(mod.id)}
            />
          ))}
        </div>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
        <button
          type="button"
          onClick={onCopy}
          className="rounded-pill bg-secondary px-5 py-2.5 text-[13px] text-ink"
        >
          Copy findings
        </button>
        <button type="button" onClick={onNew} className="rounded-pill bg-ink px-5 py-2.5 text-[13px] text-paper">
          New search
        </button>
      </div>
    </div>
  );
}
