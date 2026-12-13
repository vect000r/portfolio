import { act, fireEvent, render, screen } from "@testing-library/react"
import { createRef } from "react"
import { describe, expect, it, vi } from "vitest"
import { setReducedMotion } from "@/test/motion"
import { AnimatedBeam } from "./animated-beam"
import { HyperText } from "./hyper-text"
import { MagicCard } from "./magic-card"

function stubFrames() {
  const frames: FrameRequestCallback[] = []
  vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => frames.push(callback))
  vi.stubGlobal("cancelAnimationFrame", () => {})
  return frames
}

function visibleText(container: HTMLElement) {
  return container.querySelector(".absolute")?.textContent
}

describe("HyperText", () => {
  it("scrambles on pointer enter, keeps the real text readable and settles", () => {
    const frames = stubFrames()
    vi.spyOn(performance, "now").mockReturnValue(0)
    const { container } = render(<HyperText>Projects</HyperText>)

    fireEvent.pointerEnter(screen.getByText("Projects", { selector: ".sr-only" }).parentElement!)
    act(() => frames.shift()!(0))

    expect(visibleText(container)).not.toBe("Projects")
    expect(screen.getByText("Projects", { selector: ".sr-only" })).toBeDefined()

    act(() => frames.shift()!(600))

    expect(visibleText(container)).toBe("Projects")
  })

  it("does not scramble when motion is reduced", () => {
    setReducedMotion(true)
    const frames = stubFrames()
    render(<HyperText>Skills</HyperText>)

    fireEvent.pointerEnter(screen.getByText("Skills", { selector: ".sr-only" }).parentElement!)

    expect(frames).toHaveLength(0)
  })
})

describe("MagicCard", () => {
  it("renders its content and follows the pointer without losing it", () => {
    render(<MagicCard>Demo project</MagicCard>)

    fireEvent.pointerMove(screen.getByText("Demo project"), { clientX: 10, clientY: 10 })
    fireEvent.pointerLeave(screen.getByText("Demo project"))

    expect(screen.getByText("Demo project")).toBeDefined()
  })
})

describe("AnimatedBeam", () => {
  function beam() {
    const containerRef = createRef<HTMLDivElement>()
    const from = document.createElement("button")
    const to = document.createElement("div")
    return render(
      <div ref={containerRef}>
        <AnimatedBeam containerRef={containerRef} from={from} to={to} />
      </div>,
    ).container.querySelector("svg")!
  }

  it("is decoration with a pulsing line", () => {
    const svg = beam()

    expect(svg.getAttribute("aria-hidden")).toBe("true")
    expect(svg.querySelectorAll("path")).toHaveLength(2)
  })

  it("is one solid orchid line when motion is reduced", () => {
    setReducedMotion(true)
    const paths = beam().querySelectorAll("path")

    expect(paths).toHaveLength(1)
    expect(paths[0].getAttribute("stroke")).toBe("var(--color-orchid)")
  })
})
