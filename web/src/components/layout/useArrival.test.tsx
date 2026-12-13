import { fireEvent, render, screen } from "@testing-library/react"
import { useRef } from "react"
import { Link, MemoryRouter, useNavigate } from "react-router"
import { afterEach, expect, it, vi } from "vitest"
import { useArrival } from "@/components/layout/useArrival"

function Shell() {
  const main = useRef<HTMLElement>(null)
  const navigate = useNavigate()
  useArrival(main)
  return (
    <main ref={main} tabIndex={-1}>
      <Link to="/projects/demo">Open</Link>
      <Link to="/#contact">Contact</Link>
      <button type="button" onClick={() => navigate(-1)}>
        Back
      </button>
    </main>
  )
}

function open(path: string) {
  const scroll = vi.fn()
  vi.stubGlobal("scrollTo", scroll)
  render(
    <MemoryRouter initialEntries={[path]}>
      <Shell />
    </MemoryRouter>,
  )
  return scroll
}

afterEach(() => vi.unstubAllGlobals())

it("leaves the first page where the browser put it", () => {
  const scroll = open("/")

  expect(scroll).not.toHaveBeenCalled()
  expect(document.activeElement).toBe(document.body)
})

it("starts a new page at the top with focus on its content", () => {
  const scroll = open("/")

  fireEvent.click(screen.getByRole("link", { name: "Open" }))

  expect(scroll).toHaveBeenCalledWith({ top: 0, behavior: "instant" })
  expect(document.activeElement).toBe(screen.getByRole("main"))
})

it("leaves the scrolling to a section link", () => {
  const scroll = open("/blog")

  fireEvent.click(screen.getByRole("link", { name: "Contact" }))

  expect(scroll).not.toHaveBeenCalled()
})

it("keeps the old position when going back", () => {
  const scroll = open("/")
  fireEvent.click(screen.getByRole("link", { name: "Open" }))
  scroll.mockClear()

  fireEvent.click(screen.getByRole("button", { name: "Back" }))

  expect(scroll).not.toHaveBeenCalled()
})
