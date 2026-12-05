import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        serif: ['Georgia', '"Times New Roman"', 'Times', 'serif'],
        sans: ['-apple-system', 'BlinkMacSystemFont', '"Segoe UI"', 'Roboto',
               '"Helvetica Neue"', 'Arial', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      colors: {
        paper: "#FFF1E5",
        "paper-tint": "#F2E5DA",
        "paper-deep": "#E9DCD1",
        ink: "#33302E",
        "ink-strong": "#1A1817",
        "ink-muted": "#66605C",
        rule: "#CCC1B7",
        "rule-light": "#E6D9CE",
        ftblue: "#0F5499",
        claret: "#990F3D",
        teal: "#0D7680",
        // WORKAROUND: see ADR-0025
        up: "#006B45",
        down: "#CC0000",

        border: "#CCC1B7",
        input: "#CCC1B7",
        ring: "#0F5499",
        background: "#FFF1E5",
        foreground: "#33302E",
        primary: { DEFAULT: "#0F5499", foreground: "#FFF1E5" },
        secondary: { DEFAULT: "#F2E5DA", foreground: "#33302E" },
        destructive: { DEFAULT: "#CC0000", foreground: "#FFF1E5" },
        muted: { DEFAULT: "#F2E5DA", foreground: "#66605C" },
        accent: { DEFAULT: "#F2E5DA", foreground: "#33302E" },
        popover: { DEFAULT: "#FFF1E5", foreground: "#33302E" },
        card: { DEFAULT: "#FFF1E5", foreground: "#33302E" },
      },
      borderRadius: {
        none: "0", sm: "0", DEFAULT: "0", md: "0", lg: "0", xl: "0", full: "9999px",
      },
      boxShadow: {
        none: "none", sm: "none", DEFAULT: "none", md: "none", lg: "none", xl: "none",
      },
      keyframes: {
        marquee: {
          from: { transform: "translateX(0)" },
          to: { transform: "translateX(-50%)" },
        },
      },
      animation: {
        marquee: "marquee var(--marquee-duration, 90s) linear infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
