/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      colors: {
        brand: {
          50: "#e6fbff",
          100: "#b3f1ff",
          400: "#22d3ee",
          500: "#06b6d4",
          600: "#0891b2",
          700: "#0e7490",
        },
        ink: {
          950: "#05070d",
          900: "#0a0f1c",
          800: "#0f1626",
          700: "#1a2238",
          600: "#243049",
          500: "#34425f",
          400: "#4b5a78",
        },
        glow: {
          cyan: "#22d3ee",
          violet: "#8b5cf6",
          amber: "#f59e0b",
          red: "#ef4444",
          green: "#10b981",
        },
      },
      backgroundImage: {
        "grid-fade": "radial-gradient(circle at 50% 0%, rgba(34,211,238,0.15), transparent 60%)",
      },
      boxShadow: {
        glow: "0 0 30px rgba(34, 211, 238, 0.25)",
      },
    },
  },
  plugins: [],
};
