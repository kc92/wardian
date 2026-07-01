/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Minecraft-inspired color palette
        grass: {
          50: '#f0fdf4',
          100: '#dcfce7',
          200: '#bbf7d0',
          300: '#86efac',
          400: '#4ade80',
          500: '#5CB85C',   // Minecraft grass green
          600: '#4CAF50',
          700: '#15803d',
          800: '#166534',
          900: '#14532d',
        },
        dirt: {
          50: '#fdf8f6',
          100: '#f2e8cf',
          200: '#e7d4c3',
          300: '#c19a6b',
          400: '#a0714f',
          500: '#8B4513',   // Minecraft dirt brown
          600: '#7a3d10',
          700: '#6b350e',
          800: '#5c2c0c',
          900: '#4d250a',
        },
        diamond: {
          50: '#ecfeff',
          100: '#cffafe',
          200: '#a5f3fc',
          300: '#67e8f9',
          400: '#4DD0E1',   // Minecraft diamond blue
          500: '#00acc1',
          600: '#0891b2',
          700: '#0e7490',
          800: '#155e75',
          900: '#164e63',
        },
        stone: {
          50: '#f9fafb',
          100: '#f3f4f6',
          200: '#e5e7eb',
          300: '#d1d5db',
          400: '#9ca3af',
          500: '#9E9E9E',   // Minecraft stone gray
          600: '#757575',
          700: '#4b5563',
          800: '#374151',
          900: '#1f2937',
        },
        // Keep semantic colors
        success: {
          500: '#5CB85C',
          600: '#4CAF50',
        },
        warning: {
          500: '#f59e0b',
          600: '#d97706',
        },
        danger: {
          500: '#ef4444',
          600: '#dc2626',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        pixel: ['"Press Start 2P"', 'monospace'], // For Minecraft-style headings
      },
      boxShadow: {
        'minecraft': '4px 4px 0px 0px rgba(0, 0, 0, 0.25)',
        'minecraft-hover': '6px 6px 0px 0px rgba(0, 0, 0, 0.3)',
      },
    },
  },
  plugins: [],
}
