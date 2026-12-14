import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import { content, post, serve } from "@/test/fixtures"
import { App } from "./App"

function open(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

const meta = (selector: string) => document.head.querySelector(selector)?.getAttribute("content")

it("lists posts with date, reading time, topics and the RSS link", async () => {
  serve()
  open("/blog")

  expect((await screen.findByRole("link", { name: "Demo post" })).getAttribute("href")).toBe("/blog/first-post")
  expect(screen.getByText("5 Mar 2026")).toBeDefined()
  expect(screen.getByText("3 min read")).toBeDefined()
  expect(screen.getByRole("link", { name: "RSS feed" }).getAttribute("href")).toBe("/blog/rss.xml")
  expect((await screen.findByRole("link", { name: "Python" })).getAttribute("href")).toBe("/blog?tag=python")
  expect(screen.getByRole("link", { name: "All posts" }).getAttribute("aria-current")).toBe("page")
  await waitFor(() => expect(document.title).toBe("Writing, Ada Example"))
})

it("filters by topic and says when nothing matches", async () => {
  serve({ ...content, "/api/blog/posts?tag=python": { items: [], page: 1, pages: 0, total: 0 } })
  open("/blog")

  fireEvent.click(await screen.findByRole("link", { name: "Python" }))

  expect(await screen.findByText("No posts on this topic yet.")).toBeDefined()
  expect(screen.getByRole("link", { name: "Python" }).getAttribute("aria-current")).toBe("page")
})

it("moves between pages of posts", async () => {
  const older = { ...post, slug: "older", title: "Older demo" }
  serve({
    ...content,
    "/api/blog/posts": { items: [post], page: 1, pages: 2, total: 11 },
    "/api/blog/posts?page=2": { items: [older], page: 2, pages: 2, total: 11 },
  })
  open("/blog?page=nonsense")

  fireEvent.click(await screen.findByRole("link", { name: "Older posts" }))

  expect(await screen.findByRole("link", { name: "Older demo" })).toBeDefined()
  expect(screen.getByRole("link", { name: "Newer posts" }).getAttribute("href")).toBe("/blog")
  expect(screen.queryByRole("link", { name: "Older posts" })).toBeNull()
})

it("shows a post with its body and meta tags", async () => {
  serve()
  open("/blog/first-post")

  expect(await screen.findByRole("heading", { level: 1, name: "Demo post" })).toBeDefined()
  expect(screen.getByRole("heading", { level: 2, name: "Part one" })).toBeDefined()
  expect(screen.getByRole("link", { name: "Python" }).getAttribute("href")).toBe("/blog?tag=python")
  expect(document.title).toBe("Demo post")
  expect(meta('meta[name="description"]')).toBe("What the demo post is about.")
  expect(meta('meta[property="og:type"]')).toBe("article")
  expect(document.head.querySelector('link[rel="canonical"]')?.getAttribute("href")).toBe(
    `${window.location.origin}/blog/first-post`,
  )
})

it("says when a post does not exist", async () => {
  serve()
  open("/blog/missing")

  expect(await screen.findByRole("heading", { name: "Page not found" })).toBeDefined()
})

it("teases the three latest posts on the home page", async () => {
  const items = [1, 2, 3, 4].map((n) => ({ ...post, slug: `post-${n}`, title: `Demo ${n}` }))
  serve({ ...content, "/api/blog/posts": { items, page: 1, pages: 1, total: 4 } })
  open("/")

  expect((await screen.findByRole("link", { name: "Demo 1" })).getAttribute("href")).toBe("/blog/post-1")
  expect(screen.getByRole("heading", { level: 3, name: "Demo 3" })).toBeDefined()
  expect(screen.queryByRole("link", { name: "Demo 4" })).toBeNull()
  expect(screen.getByRole("link", { name: "All posts" }).getAttribute("href")).toBe("/blog")
})

it("says when the home page has no posts yet", async () => {
  serve({ ...content, "/api/blog/posts": { items: [], page: 1, pages: 0, total: 0 } })
  open("/")

  expect(await screen.findByText("No posts yet.")).toBeDefined()
  expect(screen.queryByRole("link", { name: "All posts" })).toBeNull()
})

it("offers other posts below the one being read", async () => {
  const other = { ...post, slug: "second-post", title: "Second demo" }
  serve({ ...content, "/api/blog/posts": { items: [post, other], page: 1, pages: 1, total: 2 } })
  open("/blog/first-post")

  expect((await screen.findByRole("link", { name: "Second demo" })).getAttribute("href")).toBe("/blog/second-post")
  expect(screen.getByRole("heading", { level: 2, name: "More writing" })).toBeDefined()
  expect(screen.queryByRole("link", { name: "Demo post" })).toBeNull()
})
