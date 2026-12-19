import { fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it, vi } from "vitest"
import { content, serve, site } from "@/test/fixtures"
import { App } from "./App"

function open(path = "/") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

function empty(overrides: Partial<typeof site> = {}) {
  serve({
    "/api/site": { ...site, site_title: "", hero_kicker: "", hero_headline: "", hero_lede: "", ...overrides },
    "/api/projects": [],
    "/api/skills": [],
    "/api/experience": [],
    "/api/education": [],
    "/api/blog/posts": { items: [], page: 1, pages: 0, total: 0 },
  })
}

it("shows the hero copy from the API inside the page layout", async () => {
  serve()
  open()

  expect((await screen.findByRole("heading", { level: 1 })).getAttribute("aria-label")).toBe("Ada Example")
  expect(screen.getByText("I build things.")).toBeDefined()
  expect(screen.getByText("Demo kicker")).toBeDefined()
  expect(screen.getByText("Photo placeholder")).toBeDefined()
  expect(screen.getByRole("main")).toBeDefined()
  expect(screen.getByRole("contentinfo").textContent).toContain("MIT")
  expect(screen.getByText("Skip to content").getAttribute("href")).toBe("#main")
  await waitFor(() => expect(document.title).toBe("Ada Example"))
})

it("replaces the placeholder with the uploaded photo and its alt text", async () => {
  const hero_photo = { url: "/media/a.webp", width: 4, height: 5, alt: "Ada at a desk" }
  serve({ ...content, "/api/site": { ...site, hero_photo } })
  open()

  expect((await screen.findByRole("img", { name: "Ada at a desk" })).getAttribute("src")).toBe("/media/a.webp")
  expect(screen.queryByText("Photo placeholder")).toBeNull()
})

it("lists projects as links to their pages", async () => {
  serve()
  open()

  const link = await screen.findByRole("link", { name: "Demo Board" })
  expect(link.getAttribute("href")).toBe("/projects/demo-board")
})

it("wires the chosen skill to the projects tagged with it", async () => {
  serve()
  open()

  const list = await screen.findByRole("list", { name: "Projects by skill" })
  const [board, tide] = within(list).getAllByRole("listitem")
  expect(board.textContent).toBe("Demo Board, uses Python")
  expect(tide.textContent).toBe("Demo Tide")

  fireEvent.focus(screen.getByRole("button", { name: "React" }))

  expect(screen.getByRole("button", { name: "React" }).getAttribute("aria-pressed")).toBe("true")
  expect(board.textContent).toBe("Demo Board")
  expect(tide.textContent).toBe("Demo Tide, uses React")
})

it("shows experience and education with readable dates", async () => {
  serve()
  open()

  expect(await screen.findByText("Mar 2024 to now")).toBeDefined()
  expect(screen.getByText("Oct 2019 to Jun 2022")).toBeDefined()
  expect(screen.getByText("Example Labs, Remote")).toBeDefined()
  expect(screen.getByText("BSc, Computing")).toBeDefined()
  expect(screen.getByText("Python, SQLite")).toBeDefined()
})

it("says the email is coming when none is set", async () => {
  serve()
  open()

  expect(await screen.findByText("Email coming soon")).toBeDefined()
  expect(screen.queryByRole("link", { name: "GitHub" })).toBeNull()
})

it("links the email address and profiles when set", async () => {
  serve({
    ...content,
    "/api/site": {
      ...site,
      contact_email: "ada@example.com",
      github_url: "https://github.com/example",
      linkedin_url: "https://linkedin.com/in/example",
    },
  })
  open()

  expect((await screen.findByRole("link", { name: "ada@example.com" })).getAttribute("href")).toBe(
    "mailto:ada@example.com",
  )
  expect(screen.getByRole("link", { name: "GitHub" }).getAttribute("href")).toBe("https://github.com/example")
  expect(screen.getByRole("link", { name: "LinkedIn" })).toBeDefined()
})

it("explains empty sections instead of inventing content", async () => {
  empty()
  open()

  expect((await screen.findByRole("heading", { level: 1 })).textContent).toBe("Nothing here yet")
  expect(await screen.findByText("No projects to show yet.")).toBeDefined()
  expect(screen.getByText("No skills listed yet.")).toBeDefined()
  expect(screen.getByText("No experience listed yet.")).toBeDefined()
  expect(screen.getByText("No education listed yet.")).toBeDefined()
})

it("scrolls to the section in the address once its content has loaded", async () => {
  const scroll = vi.fn()
  Element.prototype.scrollIntoView = scroll
  serve()
  open("/#contact")

  await screen.findByText("Email coming soon")
  await screen.findByText("Oct 2019 to Jun 2022")

  await vi.waitFor(() => expect(scroll).toHaveBeenCalled())
  expect(scroll.mock.contexts[0]).toHaveProperty("id", "contact")
})

it("shows one project with its links", async () => {
  serve()
  open("/projects/demo-board")

  expect((await screen.findByRole("heading", { level: 1 })).textContent).toBe("Demo Board")
  expect(screen.getByRole("link", { name: "Open the live site" }).getAttribute("href")).toBe("https://example.com")
  expect(screen.queryByRole("link", { name: "Read the code on GitHub" })).toBeNull()
  expect(screen.getByRole("link", { name: "All projects" }).getAttribute("href")).toBe("/#projects")
})

it("renders the project description as formatted text", async () => {
  serve()
  open("/projects/demo-board")

  const heading = await screen.findByRole("heading", { level: 2, name: "About the project" })
  const body = heading.closest("section")?.querySelector(".post-body")
  expect(body?.textContent).toContain("First line.")
})

it("shows not found for a missing project", async () => {
  serve()
  open("/projects/nope")

  expect((await screen.findByRole("heading", { name: "Page not found" })).tagName).toBe("H1")
})

it("links to every section from the main navigation", () => {
  serve()
  open()

  const nav = screen.getByRole("navigation", { name: "Main" })
  const targets = within(nav)
    .getAllByRole("link")
    .map((link) => link.getAttribute("href"))
  expect(targets).toEqual(["/", "/#projects", "/#skills", "/#experience", "/blog", "/#contact"])
})

it("underlines the text the visitor sees when a navigation link is hovered", () => {
  serve()
  open()

  for (const link of within(screen.getByRole("navigation", { name: "Main" })).getAllByRole("link").slice(1)) {
    expect(link.classList).toContain("group/link")
    expect(link.querySelector("[aria-hidden]")?.classList).toContain("group-hover/link:underline")
  }
})

it("says what to do when the content cannot be loaded", async () => {
  vi.stubGlobal("fetch", () => Promise.reject(new TypeError("offline")))
  open()

  const alerts = await screen.findAllByRole("alert")
  expect(alerts[0].textContent).toContain("Reload the page")
})

it("shows a not found page for unknown addresses", () => {
  serve()
  open("/nope")

  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Page not found")
})

it("lifts card titles above the card link so hovering them reaches the scramble", async () => {
  serve()
  open()

  const link = await screen.findByRole("link", { name: "Demo Board" })
  expect(link.firstElementChild?.classList).toContain("z-10")
})

it("keeps the tab title on the page being read", async () => {
  serve()
  open("/projects/demo-board")

  await screen.findByRole("link", { name: "Ada Example" })
  await screen.findByRole("heading", { level: 1, name: "Demo Board" })
  expect(document.title).toBe("Demo Board")

  fireEvent.click(screen.getByRole("link", { name: "All projects" }))

  await vi.waitFor(() => expect(document.title).toBe("Ada Example"))
})

it("names the tab after a missing page", () => {
  serve()
  open("/nope")

  expect(document.title).toBe("Page not found")
})

it("offers other projects below the one being read", async () => {
  serve()
  open("/projects/demo-board")

  expect((await screen.findByRole("link", { name: "Demo Tide" })).getAttribute("href")).toBe("/projects/demo-tide")
  expect(screen.getByRole("heading", { level: 2, name: "More projects" })).toBeDefined()
  expect(screen.queryByRole("link", { name: "Demo Board" })).toBeNull()
})

it("opens every inner page with the ASCII field and a title that answers the pointer", async () => {
  serve()
  for (const path of ["/projects/demo-board", "/blog", "/blog/first-post", "/nope"]) {
    const view = open(path)
    const title = await screen.findByRole("heading", { level: 1 })

    expect(view.container.querySelector("main canvas")).not.toBeNull()
    expect(title.querySelectorAll("[data-letter]").length).toBeGreaterThan(0)
    view.unmount()
  }
})
