/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}", // PASTIKAN BARIS INI ADA
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#1152d4',
          hover: '#0d43b3',
          dark: '#0d3fa3'
        },
        background: {
          light: '#f6f6f8',
          dark: '#101622'
        },
        surface: {
          light: '#ffffff',
          dark: '#1e293b',
        }
      },
      fontFamily: {
        display: ['Inter', 'sans-serif'],
        sans: ['Inter', 'sans-serif'],
      }
    },
  },
  plugins: [],
}