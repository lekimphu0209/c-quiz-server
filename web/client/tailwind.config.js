/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
      },
      colors: {
        // Pine — brand & primary action (teal-green dịu, học thuật)
        brand: {
          50: '#eef6f3',
          100: '#d5ebe3',
          200: '#aed7c9',
          300: '#7fbca9',
          400: '#529d88',
          500: '#36806c',
          600: '#2a6858',
          700: '#235447',
          800: '#1d443a',
          900: '#183831',
          950: '#0c201b',
        },
        // Ink — neutral, text, surfaces (override slate toàn cục)
        slate: {
          50: '#f4f7f7',
          100: '#e8eeee',
          200: '#d3dcdc',
          300: '#aebbbc',
          400: '#5f6f72',
          500: '#4f5f63',
          600: '#3f4c50',
          700: '#313c40',
          800: '#232d31',
          900: '#182023',
          950: '#0e1416',
        },
        // Brick — danger/destructive only (override rose toàn cục)
        rose: {
          50: '#fcf1ef',
          100: '#f8ddd8',
          200: '#f0bcb3',
          300: '#e59384',
          400: '#d86b58',
          500: '#c4503c',
          600: '#a63f2e',
          700: '#873327',
          800: '#6e2c24',
          900: '#5c2821',
          950: '#32120e',
        },
      },
      boxShadow: {
        card: '0 1px 2px 0 rgb(14 20 22 / 0.04), 0 1px 3px 0 rgb(14 20 22 / 0.06)',
        'card-hover': '0 4px 12px -2px rgb(14 20 22 / 0.10), 0 2px 6px -1px rgb(14 20 22 / 0.06)',
        clay: '0 1px 2px rgb(14 20 22 / 0.08), 0 4px 12px -2px rgb(14 20 22 / 0.10)',
        'clay-lg': '0 2px 4px rgb(14 20 22 / 0.06), 0 12px 28px -8px rgb(14 20 22 / 0.18)',
      },
      keyframes: {
        'fade-in': { '0%': { opacity: 0, transform: 'translateY(6px)' }, '100%': { opacity: 1, transform: 'translateY(0)' } },
        'pulse-soft': { '0%,100%': { opacity: 1 }, '50%': { opacity: 0.55 } },
      },
      animation: {
        'fade-in': 'fade-in 0.25s ease-out',
        'pulse-soft': 'pulse-soft 1.6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
