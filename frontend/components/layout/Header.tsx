"use client";

import { Mail, Settings, User } from "lucide-react";
import { Logo } from "@/components/Logo";

function IconButton({
  label,
  onClick,
  children,
}: {
  label: string;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      onClick={onClick}
      className="group inline-flex h-[42px] min-w-[42px] flex-row-reverse items-center overflow-hidden rounded-pill bg-secondary px-[11px] text-mute transition-[background-color,padding,color] duration-[380ms] ease-[cubic-bezier(0.32,0.72,0,1)] hover:bg-paper hover:px-4 hover:text-ink focus-visible:bg-paper focus-visible:px-4 focus-visible:text-ink"
    >
      <span className="flex shrink-0 items-center justify-center">{children}</span>
      <span className="pointer-events-none ml-0 max-w-0 overflow-hidden whitespace-nowrap text-[14px] font-medium text-ink opacity-0 translate-x-1.5 transition-[max-width,opacity,transform,margin] duration-[380ms] ease-[cubic-bezier(0.32,0.72,0,1)] group-hover:mr-[7px] group-hover:max-w-[120px] group-hover:translate-x-0 group-hover:opacity-100 group-focus-visible:mr-[7px] group-focus-visible:max-w-[120px] group-focus-visible:translate-x-0 group-focus-visible:opacity-100">
        {label}
      </span>
    </button>
  );
}

export function Header({
  authed,
  onHome,
  onSettings,
  onMessages,
  onAuth,
}: {
  authed: boolean;
  onHome: () => void;
  onSettings: () => void;
  onMessages: () => void;
  onAuth: () => void;
}) {
  return (
    <header className="flex items-start justify-between px-6 pb-2 pt-5 sm:px-8">
      <button type="button" onClick={onHome} className="flex min-w-0 items-center gap-3 text-left" aria-label="Home">
        <Logo />
        <div className="min-w-0 overflow-hidden leading-tight">
          <div className="truncate font-display text-[17px] font-medium tracking-[-0.02em] text-ink">Kaneki Kek</div>
          <div className="mt-0.5 truncate text-[13px] text-mute">What are we looking for today?</div>
        </div>
      </button>
      <div className="flex items-center gap-2.5">
        <IconButton label="Settings" onClick={onSettings}>
          <Settings size={18} strokeWidth={1.8} />
        </IconButton>
        <IconButton label="Messages" onClick={onMessages}>
          <Mail size={18} strokeWidth={1.8} />
        </IconButton>
        <IconButton label={authed ? "Account" : "Sign in"} onClick={onAuth}>
          <User size={18} strokeWidth={1.8} />
        </IconButton>
      </div>
    </header>
  );
}
