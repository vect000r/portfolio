import { fireEvent, render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { setReducedMotion } from "@/test/motion"
import { AsciiField } from "./AsciiField"
import { PressureName } from "./PressureName"

function stubCanvas() {
  const context = { clearRect: vi.fn(), fillText: vi.fn(), setTransform: vi.fn() }
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(context as never)
  vi.spyOn(HTMLCanvasElement.prototype, "getBoundingClientRect").mockReturnValue(new DOMRect(0, 0, 160, 160))
  const frames = vi.fn()
  vi.stubGlobal("requestAnimationFrame", frames)
  vi.stubGlobal("cancelAnimationFrame", () => {})
  vi.stubGlobal(
    "IntersectionObserver",
    class {
      observe() {}
      disconnect() {}
    },
  )
  Object.defineProperty(document, "fonts", { configurable: true, value: { ready: Promise.resolve() } })
  return { context, frames }
}

describe("AsciiField", () => {
  it("is decoration that animates", () => {
    const { frames } = stubCanvas()
    const { container } = render(<AsciiField />)

    expect(container.querySelector("canvas")?.getAttribute("aria-hidden")).toBe("true")
    expect(frames).toHaveBeenCalled()
  })

  it("draws one still frame when motion is reduced", async () => {
    setReducedMotion(true)
    const { context, frames } = stubCanvas()
    render(<AsciiField density={() => 1} />)
    await document.fonts.ready

    expect(context.clearRect).toHaveBeenCalled()
    expect(context.fillText).toHaveBeenCalled()
    expect(frames).not.toHaveBeenCalled()
  })
})

describe("PressureName", () => {
  function letters(text: string) {
    render(<PressureName text={text} />)
    return Array.from(screen.getByRole("heading", { name: text }).querySelectorAll<HTMLElement>("[data-letter]"))
  }

  it("makes letters heavier near the pointer", () => {
    const all = letters("Ada Ada")

    fireEvent.pointerMove(window, { clientX: 0, clientY: 0 })

    expect(all).toHaveLength(6)
    expect(all[0].style.fontWeight).toBe("900")
  })

  it("keeps the resting weight when motion is reduced", () => {
    setReducedMotion(true)
    const all = letters("Ada")

    fireEvent.pointerMove(window, { clientX: 0, clientY: 0 })

    expect(all[0].style.fontWeight).toBe("")
  })
})
