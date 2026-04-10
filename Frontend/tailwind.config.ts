/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx,jsx,js}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Plus Jakarta Sans', 'Space Grotesk', 'Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        regintel: {
          DEFAULT: '#0e1422',
          deep: '#030712',
        },
        accent: {
          primary: '#6366f1',
          secondary: '#06b6d4',
          purple: '#a855f7',
          violet: '#7c3aed',
        },
        risk: {
          high:   '#f43f5e',
          medium: '#f59e0b',
          low:    '#10b981',
        },
      },
      boxShadow: {
        glow:         '0 0 60px rgba(99,102,241,0.35)',
        'glow-lg':    '0 0 100px rgba(99,102,241,0.45)',
        'glow-red':   '0 8px 40px rgba(244,63,94,0.25)',
        'glow-amber': '0 8px 40px rgba(245,158,11,0.2)',
        'glow-green': '0 8px 40px rgba(16,185,129,0.2)',
        glass:        '0 8px 40px rgba(0,0,0,0.45)',
      },
    },
  },
  plugins: [],
};
