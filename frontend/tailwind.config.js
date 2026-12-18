/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
      },
      colors: {
        brand: {
          50: '#eef4ff',
          100: '#dbe8ff',
          200: '#bfd7ff',
          400: '#6aa0ff',
          500: '#3f83f6',
          600: '#2563eb',
          700: '#1d4fd7',
          800: '#1e40af',
          900: '#1e3a8a',
        }
      },
      boxShadow: {
        'soft': '0 1px 2px rgba(15,23,42,0.04), 0 8px 24px rgba(15,23,42,0.06)',
        'soft-dark': '0 1px 2px rgba(0,0,0,0.2), 0 8px 24px rgba(0,0,0,0.28)',
      }
    },
  },
  plugins: [],
}
