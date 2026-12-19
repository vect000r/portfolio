import { fireEvent, screen, waitFor, within } from "@testing-library/react"
import { beforeEach, expect, it, vi } from "vitest"
import { answer, open, press, sent, serveAdmin, type } from "@/test/adminServer"

const post = {
  id: 3,
  slug: "first",
  title: "First post",
  status: "published",
  publish_at: "2026-01-05T09:30:42Z",
  updated_at: "2026-01-05T09:30:42Z",
  is_demo: false,
  tags: ["Python"],
  summary: "Short",
  body_md: "Hello",
  body_html: "<p>Hello</p>",
  cover_media_id: 7,
  cover: { url: "/media/c.webp", width: 4, height: 3, alt: "A cover" },
}

beforeEach(() => {
  serveAdmin({
    "GET /api/admin/session": [[200, { username: "owner" }]],
    "GET /api/admin/blog/posts": [[200, [post]]],
    "GET /api/admin/blog/posts/3": [[200, post]],
    "GET /api/admin/blog/tags": [
      [
        200,
        [
          { name: "Python", slug: "python" },
          { name: "Web", slug: "web" },
        ],
      ],
    ],
    "POST /api/admin/blog/preview": [[200, { body_html: '<p><a href="/elsewhere">rendered</a></p>' }]],
  })
})

const textBox = () => screen.getByLabelText("Text (Markdown)") as HTMLTextAreaElement

it("lists posts with their state and marks demo content", async () => {
  answer("GET /api/admin/blog/posts", [
    200,
    [post, { ...post, id: 4, title: "Idea", status: "draft", publish_at: null, is_demo: true, tags: [] }],
  ])
  open("/admin/blog")

  expect(await screen.findByText(/^Published .* · Python$/)).toBeDefined()
  expect(screen.getByText("Draft")).toBeDefined()
  expect(screen.getByText("Demo")).toBeDefined()
  expect(screen.getByText(/demo content/)).toBeDefined()
})

it("deletes a post only after naming it and being told to", async () => {
  answer("DELETE /api/admin/blog/posts/3", [204])
  open("/admin/blog")

  fireEvent.click(await screen.findByRole("button", { name: "Delete First post" }))
  expect(screen.getByText("Delete “First post”? This cannot be undone.")).toBeDefined()
  expect(sent("DELETE")).toHaveLength(0)
  press("Yes, delete")

  await screen.findByText("Deleted “First post”.")
  expect(sent("DELETE")).toHaveLength(1)
})

it("writes a draft with an address made from the title, then keeps editing it", async () => {
  const created = { ...post, id: 3, status: "draft", publish_at: null }
  answer("POST /api/admin/blog/posts", [201, created])
  answer("GET /api/admin/blog/posts/3", [200, created])
  open("/admin/blog")

  fireEvent.click(await screen.findByRole("link", { name: "Write a post" }))
  type(/^Title/, "Żółta łódź")
  type("Summary", "Short")
  type("Tags", "Python, , SQL")
  type("Text (Markdown)", "  indented")
  press("Save draft")

  await screen.findByText("Saved. Draft.")
  expect(screen.getByRole("heading", { name: "Edit First post" })).toBeDefined()
  expect(sent("POST").find((call) => call.path === "/api/admin/blog/posts")?.body).toEqual({
    title: "Żółta łódź",
    slug: "zolta-lodz",
    summary: "Short",
    body_md: "  indented",
    tags: ["Python", "SQL"],
    cover_media_id: null,
    status: "draft",
    publish_at: null,
  })
})

it("keeps the address and the exact publish time when editing", async () => {
  answer("PUT /api/admin/blog/posts/3", [200, { ...post, title: "Renamed" }])
  open("/admin/blog/3")

  await screen.findByLabelText(/^Title/)
  type(/^Title/, "Renamed")
  expect(screen.getByText(/unsaved changes/)).toBeDefined()
  press("Update post")

  await screen.findByText(/^Saved\. Published /)
  expect(sent("PUT")[0].body).toMatchObject({ slug: "first", publish_at: post.publish_at, cover_media_id: 7 })
  expect(screen.queryByText(/unsaved changes/)).toBeNull()
})

it("schedules a post for a future time", async () => {
  answer("PUT /api/admin/blog/posts/3", [200, { ...post, publish_at: "2099-01-02T10:00:00Z" }])
  open("/admin/blog/3")

  await screen.findByLabelText("Publish date and time")
  type("Publish date and time", "2099-01-02T10:00")
  press("Schedule post")

  await screen.findByText(/^Saved\. Scheduled for /)
  const body = sent("PUT")[0].body as { publish_at: string }
  expect(body.publish_at).toBe(new Date("2099-01-02T10:00").toISOString())
})

it("offers existing tags that are not on the post yet", async () => {
  open("/admin/blog/3")

  fireEvent.click(await screen.findByRole("button", { name: "Add tag Web" }))

  expect((screen.getByLabelText("Tags") as HTMLInputElement).value).toBe("Python, Web")
  expect(screen.queryByRole("button", { name: /Add tag/ })).toBeNull()
})

it("shows the server's rendering as a preview and keeps its links from navigating", async () => {
  open("/admin/blog/3")

  const link = await screen.findByRole("link", { name: "rendered" })

  expect(sent("POST")[0].body).toEqual({ body_md: "Hello" })
  expect(fireEvent.click(link)).toBe(false)
  type("Text (Markdown)", " ")
  expect(screen.getByText("Start writing to see the post here.")).toBeDefined()
})

it("shows a taken address as the server words it", async () => {
  answer("PUT /api/admin/blog/posts/3", [409, { detail: "That address name is taken." }])
  open("/admin/blog/3")

  await screen.findByLabelText(/^Title/)
  press("Update post")

  expect(await screen.findByText("Error: That address name is taken.")).toBeDefined()
  expect(screen.getByRole("button", { name: "Update post" })).toHaveProperty("disabled", false)
})

it("marks the field the server rejects", async () => {
  answer("PUT /api/admin/blog/posts/3", [
    422,
    { detail: [{ loc: ["body", "slug"], msg: "String should match pattern" }] },
  ])
  open("/admin/blog/3")

  await screen.findByLabelText(/^Address name/)
  type(/^Address name/, "Bad Name")
  press("Update post")

  await screen.findByText("Error: Check the marked fields.")
  expect(screen.getByLabelText(/^Address name/).getAttribute("aria-invalid")).toBe("true")
})

it("puts an uploaded image where the cursor was", async () => {
  answer("POST /api/admin/media", [201, { id: 9, url: "/media/b.webp", width: 2, height: 2, alt: "A [small] cat" }])
  open("/admin/blog/3")

  await screen.findByLabelText("Text (Markdown)")
  type("Text (Markdown)", "beforeafter")
  textBox().setSelectionRange(6, 6)
  fireEvent.blur(textBox())
  const picker = within(screen.getByRole("group", { name: "Image inside the text" }))
  const file = new File(["x"], "cat.png", { type: "image/png" })
  fireEvent.change(picker.getByLabelText("Choose an image"), { target: { files: [file] } })

  await waitFor(() => expect(textBox().value).toBe("before![A \\[small\\] cat](/media/b.webp)after"))
})

it("asks before leaving with unsaved changes", async () => {
  const confirm = vi.fn(() => false)
  vi.stubGlobal("confirm", confirm)
  open("/admin/blog/3")

  await screen.findByLabelText(/^Title/)
  type(/^Title/, "Changed")
  fireEvent.click(screen.getByRole("link", { name: "Skills" }))
  expect(confirm).toHaveBeenCalledOnce()
  press("Back to posts")
  press("Keep writing")
  expect(screen.getByLabelText(/^Title/)).toHaveProperty("value", "Changed")
  press("Back to posts")
  press("Yes, leave")

  expect(await screen.findByRole("heading", { name: "Blog" })).toBeDefined()
})
