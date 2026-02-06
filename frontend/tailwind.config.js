/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'dash-bg': '#0f1117',
        'dash-card': '#1a1d29',
        'dash-border': '#2a2d3a',
        'dash-accent': '#6366f1',
        'dash-green': '#22c55e',
        'dash-red': '#ef4444',
        'dash-yellow': '#eab308',
        'dash-blue': '#3b82f6',
        'dash-cyan': '#06b6d4',
        'dash-purple': '#a855f7',
      },
    },
  },
  plugins: [],
};
