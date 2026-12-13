import { render, screen, within } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it, vi } from "vitest"
import { App } from "./App"

const site = { site_title: "Ada Example", hero_headline: "I build things." }

function open(path: string, response: () => Promise<Response>) {
  vi.stubGlobal("fetch", vi.fn(response))
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

const ok = () => Promise.resolve(Response.json(site))

it("shows the site copy from the API inside the page layout", async () => {
  open("/", ok)

  expect((await screen.findByRole("heading", { level: 1 })).textContent).toBe("Ada Example")
  expect(screen.getByText("I build things.")).toBeDefined()
  expect(screen.getByRole("main")).toBeDefined()
  expect(screen.getByRole("contentinfo").textContent).toContain("MIT")
  expect(screen.getByText("Skip to content").getAttribute("href")).toBe("#main")
  expect(document.title).toBe("Ada Example")
})

it("links to every section from the main navigation", () => {
  open("/", ok)

  const nav = screen.getByRole("navigation", { name: "Main" })
  const targets = within(nav)
    .getAllByRole("link")
    .map((link) => link.getAttribute("href"))
  expect(targets).toEqual(["/", "/#projects", "/#skills", "/#experience", "/blog", "/#contact"])
})

it("underlines the text the visitor sees when a navigation link is hovered", () => {
  open("/", ok)

  for (const link of within(screen.getByRole("navigation", { name: "Main" })).getAllByRole("link").slice(1)) {
    expect(link.classList).toContain("group/link")
    expect(link.querySelector(".absolute")?.classList).toContain("group-hover/link:underline")
  }
})

it("says what to do when the site copy cannot be loaded", async () => {
  open("/", () => Promise.reject(new TypeError("offline")))

  expect((await screen.findByRole("alert")).textContent).toContain("Reload the page")
})

it("shows a not found page for unknown addresses", () => {
  open("/nope", ok)

  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Page not found")
})
