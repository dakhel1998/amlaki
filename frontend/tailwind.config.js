/** @type {import('tailwindcss').Config} */
/*
 * "Amlaki" identity — Navy & Cobalt.
 *   brand   : cobalt / royal blue — primary actions, identity, the dues series
 *   accent  : cyan — highlights, active states, the growth line in the logo
 *   night   : navy — sidebar and dark brand surfaces
 *   ink/surface : cool neutrals
 *   due / cash / collected : validated chart series (cobalt / orange / teal)
 *   good / warn / bad / idle : reserved statuses (always with icon + label)
 */
export default {
  content: ['./index.html', './src/**/*.{vue,ts}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"IBM Plex Sans Arabic"', 'system-ui', 'Segoe UI', 'Tahoma', 'sans-serif'],
        display: ['"Readex Pro"', '"IBM Plex Sans Arabic"', 'system-ui', 'sans-serif'],
      },
      colors: {
        brand: {
          50: '#eef3ff', 100: '#dce6fe', 200: '#bfd1fd', 300: '#93b2fb', 400: '#6189f6',
          500: '#3d68ef', 600: '#2457e6', 700: '#1c45c4', 800: '#1c3a9e', 900: '#1c357d', 950: '#14214b',
        },
        accent: {
          50: '#ecfbff', 100: '#d3f4fd', 200: '#a9e9fb', 300: '#6fd9f6', 400: '#2fc6ee', 500: '#0eaad8',
          600: '#0b88b4', 700: '#0f6c90', 800: '#145a76', 900: '#164b63',
        },
        night: { 950: '#060d1f', 900: '#0b1630', 800: '#111f40', 700: '#1a2b54', 600: '#243868', text: '#a3b2d1' },
        ink: { DEFAULT: '#0f172a', soft: '#3b4560', muted: '#64708a', faint: '#9aa4b8' },
        surface: {
          DEFAULT: '#f4f6fa', card: '#ffffff', line: '#e4e8f0', strong: '#d3d9e4', hover: '#f7f9fc', sunken: '#f9fafc',
        },
        // Chart series — validated categorical palette (CVD-safe)
        due: { DEFAULT: '#2457e6', text: '#1c45c4', bg: '#eef3ff', line: '#c9d7fb' },
        cash: { DEFAULT: '#f2892e', text: '#b4561a', bg: '#fff4ea', line: '#fbd5b5', soft: '#fffaf5' },
        collected: { DEFAULT: '#0fa3a3', text: '#0b7878', bg: '#e8f7f7', line: '#b3e4e4' },
        // Status (reserved)
        good: { DEFAULT: '#16a34a', text: '#15803d', bg: '#ecfdf3', line: '#bbefcf' },
        warn: { DEFAULT: '#f5a524', text: '#a15c07', bg: '#fff8eb', line: '#fadb9f' },
        bad: { DEFAULT: '#e5484d', text: '#c02a2f', bg: '#fef1f1', line: '#fbcaca' },
        idle: { DEFAULT: '#a1a9b8', text: '#586179', bg: '#f1f3f7', line: '#dde2ea' },
      },
      borderRadius: { '4xl': '28px' },
      boxShadow: {
        xs: '0 1px 2px rgba(15,23,42,.05)',
        card: '0 1px 2px rgba(15,23,42,.04), 0 2px 10px -3px rgba(15,23,42,.07)',
        lift: '0 2px 4px rgba(15,23,42,.04), 0 14px 28px -10px rgba(15,23,42,.16)',
        pop: '0 18px 44px -12px rgba(11,22,48,.3), 0 4px 10px -4px rgba(15,23,42,.08)',
        brand: '0 1px 0 rgba(255,255,255,.16) inset, 0 1px 2px rgba(20,33,75,.25), 0 6px 16px -6px rgba(36,87,230,.55)',
        accent: '0 1px 0 rgba(255,255,255,.3) inset, 0 6px 16px -6px rgba(14,170,216,.6)',
      },
      keyframes: {
        rise: { from: { opacity: '0', transform: 'translateY(6px)' }, to: { opacity: '1', transform: 'none' } },
        shimmer: { '100%': { transform: 'translateX(100%)' } },
      },
      animation: { rise: 'rise .35s cubic-bezier(.2,.7,.2,1) both' },
    },
  },
  plugins: [],
}
