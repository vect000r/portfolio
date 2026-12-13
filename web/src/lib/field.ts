export const RAMP = " .·:-=+*#%@"

export type Point = { x: number; y: number }

export type Ripple = Point & { age: number }

export const REACH = 180
const RIPPLE_SPEED = 420
const RIPPLE_WIDTH = 46
export const RIPPLE_LIFE = 1.6

export function pressure(cell: Point, pointer: Point | null, reach = REACH) {
  if (!pointer) return 0
  const distance = Math.hypot(cell.x - pointer.x, cell.y - pointer.y)
  if (distance >= reach) return 0
  return (1 - distance / reach) ** 2
}

export function rippleAt(cell: Point, ripple: Ripple) {
  const distance = Math.hypot(cell.x - ripple.x, cell.y - ripple.y)
  const offset = Math.abs(distance - ripple.age * RIPPLE_SPEED)
  if (offset >= RIPPLE_WIDTH) return 0
  return (1 - offset / RIPPLE_WIDTH) * Math.max(0, 1 - ripple.age / RIPPLE_LIFE)
}

export function drift(cell: Point, time: number) {
  const wave =
    Math.sin(cell.x * 0.011 + time * 0.55) +
    Math.sin(cell.y * 0.017 - time * 0.4) +
    Math.sin((cell.x + cell.y) * 0.006 + time * 0.25)
  return Math.max(0, wave / 3)
}

export function glyphFor(level: number) {
  const index = Math.round(Math.min(1, Math.max(0, level)) * (RAMP.length - 1))
  return RAMP[index]
}

export function portraitDensity(u: number, v: number) {
  const head = ((u - 0.5) / 0.2) ** 2 + ((v - 0.36) / 0.19) ** 2
  const shoulders = ((u - 0.5) / 0.42) ** 2 + ((v - 1.02) / 0.38) ** 2
  if (head < 1) return 0.95 - head * 0.3
  if (shoulders < 1) return 0.86 - shoulders * 0.25
  return 0.06
}
