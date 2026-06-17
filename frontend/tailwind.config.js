/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        mandi: {
          green: '#25D366',
          dark: '#075E54',
          light: '#DCF8C6',
          teal: '#128C7E',
        },
      },
    },
  },
  plugins: [],
}
