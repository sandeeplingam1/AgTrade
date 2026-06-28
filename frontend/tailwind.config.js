/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        dark: { DEFAULT: '#0a0a0a', card: '#1a1a1a', border: '#2a2a2a' },
        dark2: '#141414',
        green: { DEFAULT: '#00c853', dark: '#00a844' },
        red: { DEFAULT: '#ff1744', dark: '#d50000' },
        accent: { DEFAULT: '#448aff' },
      },
    },
  },
  plugins: [],
}
