import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eefbf7",
          100: "#d5f5eb",
          500: "#0f9f7d",
          600: "#0b7f65",
          700: "#0a6552",
          900: "#083e33",
        },
        risk: {
          low: "#15803d",
          moderate: "#d97706",
          attention: "#dc2626",
          nodata: "#94a3b8",
        },
      },
    },
  },
  plugins: [],
};

export default config;
