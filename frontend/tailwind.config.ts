import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "var(--color-paper)",
        card: "var(--color-paper-2)",
        secondary: "var(--color-paper-3)",
        ink: "var(--color-ink)",
        "ink-2": "var(--color-ink-2)",
        mute: "var(--color-muted)",
        accent: "var(--accent)",
        ok: "var(--color-success)",
        err: "var(--color-error)",
        warn: "var(--color-warn)",
        paper: "var(--color-paper)",
        rule: "var(--color-rule)",
        overlay: "var(--color-overlay)",
      },
      fontFamily: {
        sans: ["var(--font-body)"],
        display: ["var(--font-display)"],
      },
      borderRadius: {
        card: "var(--radius-card)",
        pill: "var(--radius-pill)",
      },
      boxShadow: {
        search: "0 0 0 var(--rule-hair) var(--color-rule)",
      },
      transitionTimingFunction: {
        out: "var(--ease-out)",
      },
      transitionDuration: {
        short: "var(--dur-short)",
        long: "var(--dur-long)",
      },
    },
  },
  plugins: [],
};

export default config;
