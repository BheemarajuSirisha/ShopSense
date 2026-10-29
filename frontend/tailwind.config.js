/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Plum Magenta Blush Theme
        plum: {
          dark: '#0F2C33',
          DEFAULT: '#14363E',
          base: '#2BB8BF',
          light: '#183C45',
        },
        magenta: {
          dark: '#2BB8BF',
          DEFAULT: '#52DEE5',
          hover: '#52DEE5',
          light: '#52DEE5',
        },
        pink: {
          accent: '#52DEE5',
          light: '#52DEE5',
          tint: '#E0F7F8',
          border: '#BCEEF1',
        },
        blush: {
          50: '#F7FEFF',
          100: '#F0FCFD',
          200: '#E0F7F8',
          300: '#BCEEF1',
          DEFAULT: '#F0FCFD',
        },
        primary: {
          50: '#E0F7F8',
          100: '#52DEE5',
          200: '#85E8ED',
          300: '#52DEE5',
          400: '#52DEE5',
          500: '#52DEE5', // Primary Magenta #52DEE5
          600: '#2BB8BF',
          700: '#2BB8BF', // Primary Dark #2BB8BF
          800: '#14363E',
          900: '#0F2C33', // Deep Plum #0F2C33
          DEFAULT: '#52DEE5',
          dark: '#2BB8BF',
          accent: '#52DEE5',
          light: '#52DEE5',
          tint: '#E0F7F8',
        },
        // Backward-compatible aliases mapped to Plum Magenta Blush
        mauve: {
          50: '#E0F7F8',
          100: '#52DEE5',
          200: '#85E8ED',
          300: '#52DEE5',
          400: '#52DEE5',
          500: '#52DEE5',
          600: '#2BB8BF',
          700: '#2BB8BF',
          800: '#14363E',
          900: '#0F2C33',
        },
        maroon: {
          50: '#E0F7F8',
          100: '#52DEE5',
          200: '#85E8ED',
          300: '#52DEE5',
          400: '#52DEE5',
          500: '#52DEE5',
          600: '#2BB8BF',
          700: '#2BB8BF',
          800: '#14363E',
          900: '#0F2C33',
        },
        gold: {
          50: '#FFF9E6',
          100: '#FFF0B8',
          200: '#FFE28A',
          300: '#FFD45C',
          400: '#52DEE5',
          500: '#52DEE5',
        },
        ivory: {
          50: '#FFFFFF',
          100: '#F0FCFD',
          200: '#FFFFFF',
          300: '#BCEEF1',
        },
        brand: {
          heading: '#3B0A33',
          body: '#6B4A62',
          muted: '#A98AA0',
          text: '#3B0A33',
        },
      },
      textColor: {
        heading: '#3B0A33',
        body: '#6B4A62',
        muted: '#A98AA0',
      },
      backgroundColor: {
        page: '#F0FCFD',
        card: '#FFFFFF',
      },
      borderColor: {
        plum: '#BCEEF1',
      },
      fontFamily: {
        sans: ['Poppins', 'system-ui', '-apple-system', 'sans-serif'],
        serif: ['Poppins', 'system-ui', 'sans-serif'],
        heading: ['Poppins', 'sans-serif'],
      },
      boxShadow: {
        'plum': '0 8px 24px rgba(82, 222, 229, 0.08)',
        'plum-hover': '0 14px 30px rgba(82, 222, 229, 0.14)',
        'luxe': '0 8px 24px rgba(82, 222, 229, 0.08)',
        'luxe-hover': '0 14px 30px rgba(82, 222, 229, 0.14)',
        'magenta-glow': '0 0 20px rgba(82, 222, 229, 0.35)',
        'pink-glow': '0 0 15px rgba(82, 222, 229, 0.30)',
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.5rem',
      }
    },
  },
  plugins: [],
}
