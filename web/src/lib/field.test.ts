import { describe, expect, it } from "vitest"
import { cardSpan } from "./cardSpan"
import { period } from "./dates"
import { glyphFor, portraitDensity, pressure, RAMP, rippleAt, RIPPLE_LIFE } from "./field"

describe("field", () => {
  it("presses harder closer to the pointer and not at all out of reach", () => {
    const pointer = { x: 0, y: 0 }
    expect(pressure({ x: 0, y: 0 }, pointer)).toBe(1)
    expect(pressure({ x: 40, y: 0 }, pointer)).toBeGreaterThan(pressure({ x: 90, y: 0 }, pointer))
    expect(pressure({ x: 900, y: 0 }, pointer)).toBe(0)
    expect(pressure({ x: 0, y: 0 }, null)).toBe(0)
  })

  it("fades a ripple out at the end of its life", () => {
    expect(rippleAt({ x: 0, y: 0 }, { x: 0, y: 0, age: 0 })).toBe(1)
    expect(rippleAt({ x: 420 * RIPPLE_LIFE, y: 0 }, { x: 0, y: 0, age: RIPPLE_LIFE })).toBe(0)
  })

  it("clamps glyphs to the ramp", () => {
    expect(glyphFor(-1)).toBe(RAMP[0])
    expect(glyphFor(5)).toBe(RAMP.at(-1))
  })

  it("draws a denser figure than its background", () => {
    expect(portraitDensity(0.5, 0.36)).toBeGreaterThan(portraitDensity(0.05, 0.05))
  })
})

describe("project grid", () => {
  it.each([1, 2, 3, 4, 5, 6, 7, 8, 9])("fills every row with %i projects", (count) => {
    let column = 0
    for (let index = 0; index < count; index++) {
      column += cardSpan(index, count)
      expect(column).toBeLessThanOrEqual(3)
      if (column === 3) column = 0
    }
    expect(column).toBe(0)
  })
})

describe("period", () => {
  it("names the months and marks an open end", () => {
    expect(period("2024-01-01", null)).toBe("Jan 2024 to now")
    expect(period("2020-12-31", "2021-01-01")).toBe("Dec 2020 to Jan 2021")
  })
})
