import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        background: "oklch(var(--background-ch) / <alpha-value>)",
        foreground: "oklch(var(--foreground-ch) / <alpha-value>)",
        card: "oklch(var(--card-ch) / <alpha-value>)",
        "card-foreground": "oklch(var(--card-foreground-ch) / <alpha-value>)",
        popover: "oklch(var(--popover-ch) / <alpha-value>)",
        "popover-foreground": "oklch(var(--popover-foreground-ch) / <alpha-value>)",
        primary: "oklch(var(--primary-ch) / <alpha-value>)",
        "primary-foreground": "oklch(var(--primary-foreground-ch) / <alpha-value>)",
        secondary: "oklch(var(--secondary-ch) / <alpha-value>)",
        "secondary-foreground": "oklch(var(--secondary-foreground-ch) / <alpha-value>)",
        muted: "oklch(var(--muted-ch) / <alpha-value>)",
        "muted-foreground": "oklch(var(--muted-foreground-ch) / <alpha-value>)",
        accent: "oklch(var(--accent-ch) / <alpha-value>)",
        "accent-foreground": "oklch(var(--accent-foreground-ch) / <alpha-value>)",
        border: "oklch(var(--border-ch) / <alpha-value>)",
        input: "oklch(var(--input-ch) / <alpha-value>)",
        ring: "oklch(var(--ring-ch) / <alpha-value>)",
        success: "oklch(var(--success-ch) / <alpha-value>)",
        "success-soft": "oklch(var(--success-soft-ch) / <alpha-value>)",
        warning: "oklch(var(--warning-ch) / <alpha-value>)",
        "warning-soft": "oklch(var(--warning-soft-ch) / <alpha-value>)",
        info: "oklch(var(--info-ch) / <alpha-value>)",
        "info-soft": "oklch(var(--info-soft-ch) / <alpha-value>)",
        danger: "oklch(var(--danger-ch) / <alpha-value>)",
        "danger-soft": "oklch(var(--danger-soft-ch) / <alpha-value>)",
      },
    },
  },
  plugins: [],
};

export default config;
