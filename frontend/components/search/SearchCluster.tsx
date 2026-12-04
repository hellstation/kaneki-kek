"use client";

import { ArrowUp, Search, Sparkles } from "lucide-react";

export function SearchCluster({
  query,
  setQuery,
  mode,
  setMode,
  onSubmit,
  compact,
}: {
  query: string;
  setQuery: (v: string) => void;
  mode: "search" | "ai";
  setMode: (m: "search" | "ai") => void;
  onSubmit: () => void;
  compact?: boolean;
}) {
  return (
    <div className={`mx-auto w-full ${compact ? "max-w-[720px]" : "max-w-[640px]"} px-4`}>
      <div className="mb-4 flex justify-center">
        <div className="inline-flex items-center gap-1 rounded-pill bg-paper p-1 ring-1 ring-rule">
          <button
            type="button"
            onClick={() => setMode("search")}
            className={`inline-flex h-[34px] items-center gap-1.5 rounded-pill px-4 text-[13px] font-medium transition-[background-color,color] duration-short ease-out ${
              mode === "search" ? "bg-secondary text-ink" : "bg-transparent text-mute hover:text-ink"
            }`}
          >
            <Search size={16} strokeWidth={2} />
            Standard search
          </button>
          <button
            type="button"
            onClick={() => setMode("ai")}
            className={`inline-flex h-[34px] items-center gap-1.5 rounded-pill px-4 text-[13px] font-medium transition-[background-color,color] duration-short ease-out ${
              mode === "ai" ? "bg-secondary text-ink" : "bg-transparent text-mute hover:text-ink"
            }`}
          >
            <Sparkles size={16} strokeWidth={2} />
            AI Analysis
          </button>
        </div>
      </div>
      <form
        className="relative"
        onSubmit={(e) => {
          e.preventDefault();
          onSubmit();
        }}
      >
        <label htmlFor="osint-query" className="sr-only">
          Search query
        </label>
        <input
          id="osint-query"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter a username, domain, IP, email, or phone..."
          className="h-[58px] w-full rounded-pill bg-card pl-6 pr-16 text-[15px] text-ink shadow-search outline outline-2 outline-transparent outline-offset-[-3px] placeholder:text-mute focus-visible:outline-[var(--color-ink-2)]"
        />
        <button
          type="submit"
          aria-label="Search"
          className="search-submit absolute right-2 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-pill bg-ink text-paper transition-[transform,background-color] duration-short ease-out hover:bg-ink-2 active:scale-95"
        >
          <span className="search-submit-arrow inline-flex">
            <ArrowUp size={18} strokeWidth={2.4} />
          </span>
        </button>
      </form>
    </div>
  );
}
