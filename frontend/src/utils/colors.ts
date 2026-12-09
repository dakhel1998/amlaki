/** Chart colours — mirror the tailwind tokens (tailwind.config.js).
 *  Categorical slots in fixed order (validated, CVD-safe): cobalt (dues) → orange (actual cash) → teal (collected).
 *  Status colours are reserved for states and always shown with labels/icons. */
export const SERIES = {
  due: '#2457e6',
  cash: '#f2892e',
  collected: '#0fa3a3',
}
export const STATUS = { overdue: '#e5484d', good: '#16a34a', soon: '#f5a524', neutral: '#dde2ea' }
export const CHART_TEXT = '#64708a'
export const CHART_GRID = '#edf0f5'
export const CHART_AXIS = '#dde2ea'
export const CHART_INK = '#0f172a'
export const CHART_INK_SOFT = '#3b4560'
export const CHART_LINE = '#e4e8f0'
export const CHART_FONT = 'IBM Plex Sans Arabic'
export const CHART_DISPLAY_FONT = 'Readex Pro'
