export interface FloorRow {
  name: string; level: number; units_count: number; kind: string; prefix: string
  start_number: number; pad: number; expected_annual_rent: string
}

type Tr = (k: string, p?: Record<string, unknown>) => string

/** Sensible defaults: ground floor = shops 01..06, upper floor n = apartments n01.. */
export function defaultFloor(level: number, tr: Tr): FloorRow {
  const ground = level === 0
  return {
    name: ground ? tr('properties.groundFloor') : tr('properties.floorN', { n: level }),
    level,
    units_count: ground ? 6 : 4,
    kind: ground ? 'shop' : 'apartment',
    prefix: ground ? tr('kind.unit.shop') : tr('kind.unit.apartment'),
    start_number: ground ? 1 : level * 100 + 1,
    pad: ground ? 2 : 0,
    expected_annual_rent: '0',
  }
}
