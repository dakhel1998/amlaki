/** Shared Chart.js styling so every chart in the app reads as one system. */
import { CHART_AXIS, CHART_FONT, CHART_GRID, CHART_INK, CHART_INK_SOFT, CHART_LINE, CHART_TEXT } from './colors'

export function tooltipTheme(rtl: boolean) {
  return {
    rtl,
    textDirection: rtl ? 'rtl' : 'ltr',
    backgroundColor: 'rgba(255,255,255,.98)',
    titleColor: CHART_INK,
    bodyColor: CHART_INK_SOFT,
    borderColor: CHART_LINE,
    borderWidth: 1,
    padding: { top: 10, bottom: 10, left: 12, right: 12 },
    cornerRadius: 12,
    boxPadding: 6,
    boxWidth: 9,
    boxHeight: 9,
    usePointStyle: true,
    caretSize: 6,
    titleFont: { family: CHART_FONT, weight: 600 as const, size: 13 },
    bodyFont: { family: CHART_FONT, size: 12.5 },
    titleMarginBottom: 8,
  }
}

export const tickFont = { family: CHART_FONT, size: 11.5 }

export function valueAxisTheme() {
  return {
    beginAtZero: true,
    // keeps a clean 0…1,000 scale while there is no data yet (ignored once real amounts exceed it)
    suggestedMax: 1000,
    grid: { color: CHART_GRID, drawTicks: false },
    border: { display: false, dash: [3, 4] },
    ticks: { color: CHART_TEXT, font: tickFont, padding: 10, maxTicksLimit: 6 },
  }
}

export function categoryAxisTheme() {
  return {
    grid: { display: false },
    border: { color: CHART_AXIS },
    ticks: { color: CHART_TEXT, font: { ...tickFont, size: 12 }, padding: 6 },
  }
}

/** Swatch for a tooltip row — a rounded square in the series colour. */
export function swatch(color: string) {
  return { borderColor: color, backgroundColor: color, borderWidth: 0, borderRadius: 3 }
}
