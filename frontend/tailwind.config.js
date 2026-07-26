/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dna: {
          base: '#0a0f1e',
          surface: '#111827',
          elevated: '#1a2236',
          cyan: '#06b6d4',
          purple: '#8b5cf6',
          amber: '#f59e0b',
          rose: '#f43f5e',
          emerald: '#10b981',
          slate: '#64748b'
        }
      },
      animation: {
        'helix-spin': 'helixSpin 20s linear infinite',
        'helix-float': 'helixFloat 6s ease-in-out infinite',
        'pulse-glow': 'pulseGlow 2s ease-in-out infinite',
        'dna-wave': 'dnaWave 3s ease-in-out infinite',
      },
      keyframes: {
        helixSpin: {
          '0%': { transform: 'rotateY(0deg)' },
          '100%': { transform: 'rotateY(360deg)' },
        },
        helixFloat: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-20px)' },
        },
        pulseGlow: {
          '0%, 100%': { opacity: '0.4', transform: 'scale(1)' },
          '50%': { opacity: '1', transform: 'scale(1.05)' },
        },
        dnaWave: {
          '0%, 100%': { transform: 'translateX(0) scaleY(1)' },
          '50%': { transform: 'translateX(10px) scaleY(1.1)' },
        }
      }
    },
  },
  plugins: [],
}
