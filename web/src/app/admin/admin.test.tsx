import { fireEvent, render, screen, waitFor } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { beforeEach, expect, it, vi } from "vitest"
import { App } from "@/app/App"

type Call = { method: string; path: string; body: unknown; headers: Headers }
type Reply = [number, unknown?, Record<string, string>?]

const calls: Call[] = []
let replies: Record<string, Reply[]>

const skill = (id: number, name: string, is_demo = false) => ({ id, order: id, is_demo, name })

const site = {
  site_title: "Ada Example",
  hero_kicker: "",
  hero_headline: "",
  hero_lede: "",
  hero_photo_id: null,
  hero_photo: null,
  about_md: "",
  contact_email: "",
  github_url: "",
  linkedin_url: "",
}

function answer(route: string, ...queue: Reply[]) {
  replies[route] = queue
}

beforeEach(() => {
  calls.length = 0
  replies = {
    "GET /api/admin/session": [[200, { username: "owner" }]],
    "GET /api/admin/demo": [[200, { demo: false }]],
    "GET /api/admin/projects": [[200, []]],
    "GET /api/admin/skills": [[200, [skill(1, "Python"), skill(2, "React")]]],
    "GET /api/admin/site": [[200, site]],
  }
  vi.spyOn(document, "cookie", "get").mockReturnValue("__Host-csrf=token")
  vi.stubGlobal("fetch", (url: string, init: RequestInit) => {
    const method = init.method ?? "GET"
    const path = url.split("?")[0]
    const body = typeof init.body === "string" ? (JSON.parse(init.body) as unknown) : init.body
    calls.push({ method, path: url, body, headers: init.headers as Headers })
    const queue = replies[`${method} ${path}`]
    if (!queue) return Promise.reject(new Error(`unexpected ${method} ${path}`))
    const [status, payload, headers] = queue.length > 1 ? queue.shift()! : queue[0]
    return Promise.resolve(
      new Response(status === 204 ? null : JSON.stringify(payload ?? {}), { status, headers }),
    )
  })
})

function open(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

const type = (label: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }))
const sent = (method: string) => calls.filter((call) => call.method === method)

it("signs in with the password and then the code", async () => {
  answer("GET /api/admin/session", [401, { detail: "Sign in required" }])
  answer("POST /api/admin/login", [204])
  answer("POST /api/admin/login/code", [204])
  open("/admin")

  await screen.findByRole("heading", { name: "Sign in" })
  type("Username", "owner")
  type("Password", "secret words")
  press("Continue")
  await screen.findByLabelText(/authenticator app/)
  type(/authenticator app/, " 123456 ")
  press("Sign in")

  expect(await screen.findByRole("navigation", { name: "Admin" })).toBeDefined()
  expect(sent("POST").map((call) => call.body)).toEqual([
    { username: "owner", password: "secret words" },
    { code: "123456" },
  ])
})

it("says how long to wait when sign-in is locked", async () => {
  answer("GET /api/admin/session", [401, { detail: "Sign in required" }])
  answer("POST /api/admin/login", [429, { detail: "Too many failed attempts." }, { "Retry-After": "90" }])
  open("/admin")

  await screen.findByRole("heading", { name: "Sign in" })
  type("Username", "owner")
  type("Password", "wrong")
  press("Continue")

  expect((await screen.findByRole("alert")).textContent).toBe("Error: Too many failed attempts. Wait 2 minutes.")
})

it("offers a retry when the session cannot be checked", async () => {
  answer("GET /api/admin/session", [503, { detail: "Admin is not configured" }], [200, { username: "owner" }])
  open("/admin")

  expect((await screen.findByRole("alert")).textContent).toContain("not configured")
  press("Try again")

  expect(await screen.findByRole("navigation", { name: "Admin" })).toBeDefined()
})

it("adds a project with tidy values and the CSRF token", async () => {
  answer("POST /api/admin/projects", [201, { id: 1, order: 0, is_demo: false, title: "Board" }])
  open("/admin")

  fireEvent.click(await screen.findByRole("button", { name: "Add project" }))
  type(/^Title/, "Board")
  type(/^Address name/, "board")
  type(/^Summary/, "Short")
  type("GitHub link", "https://github.com/example/board")
  type("Tags", "Python, ,SQL ")
  press("Save project")

  expect((await screen.findByText("Saved “Board”.")).getAttribute("role")).toBe("status")
  const [post] = sent("POST")
  expect(post.headers.get("X-CSRF-Token")).toBe("token")
  expect(post.body).toEqual({
    title: "Board",
    slug: "board",
    short_description: "Short",
    description: "",
    live_url: "",
    github_url: "https://github.com/example/board",
    tags: ["Python", "SQL"],
    image_id: null,
  })
})

it("shows the server's problems next to their fields", async () => {
  answer("POST /api/admin/skills", [
    422,
    { detail: [{ loc: ["body", "name"], msg: "String should have at least 1 character" }] },
  ])
  open("/admin/skills")

  fireEvent.click(await screen.findByRole("button", { name: "Add skill" }))
  type(/^Name/, " ")
  press("Save skill")

  await screen.findByText("Error: Check the marked fields.")
  expect(screen.getByText("Error: String should have at least 1 character")).toBeDefined()
  expect(screen.getByLabelText(/^Name/).getAttribute("aria-invalid")).toBe("true")
})

it("edits an existing item", async () => {
  answer("PUT /api/admin/skills/1", [200, skill(1, "Rust")])
  open("/admin/skills")

  fireEvent.click(await screen.findByRole("button", { name: "Edit Python" }))
  type(/^Name/, "Rust")
  press("Save skill")

  await screen.findByText("Saved “Rust”.")
  expect(sent("PUT")[0].body).toEqual({ name: "Rust" })
})

it("deletes only after naming the item and being told to", async () => {
  answer("DELETE /api/admin/skills/1", [204])
  open("/admin/skills")

  fireEvent.click(await screen.findByRole("button", { name: "Delete Python" }))
  expect(screen.getByText("Delete “Python”? This cannot be undone.")).toBeDefined()
  press("Keep it")
  expect(sent("DELETE")).toHaveLength(0)

  press("Delete Python")
  press("Yes, delete")

  await screen.findByText("Deleted “Python”.")
  expect(sent("DELETE")).toHaveLength(1)
})

it("saves the new order", async () => {
  answer("PUT /api/admin/skills/order", [204])
  open("/admin/skills")

  fireEvent.click(await screen.findByRole("button", { name: "Move React up" }))

  await screen.findByText("Order saved.")
  expect(sent("PUT")[0].body).toEqual({ ids: [2, 1] })
})

it("marks demo content", async () => {
  answer("GET /api/admin/skills", [200, [skill(1, "Python", true)]])
  open("/admin/skills")

  expect(await screen.findByText(/demo content/)).toBeDefined()
  expect(screen.getByText("Demo")).toBeDefined()
})

it("uploads an image with its alt text and saves it with the site", async () => {
  const image = { id: 7, url: "/media/a.webp", width: 4, height: 5, alt: "Ada at a desk" }
  answer("POST /api/admin/media", [201, image])
  answer("PUT /api/admin/site", [200, site])
  open("/admin/site")
  const file = new File(["x"], "me.png", { type: "image/png" })

  await screen.findByLabelText("Choose an image")
  type("Alt text for the next upload", "Ada at a desk")
  fireEvent.change(screen.getByLabelText("Choose an image"), { target: { files: [file] } })
  expect(await screen.findByRole("img", { name: "Ada at a desk" })).toBeDefined()
  press("Save site")

  await screen.findByText("Saved.")
  expect(sent("POST")[0].path).toBe("/api/admin/media?alt=Ada%20at%20a%20desk")
  expect(sent("POST")[0].body).toBe(file)
  expect(sent("PUT")[0].body).toMatchObject({ site_title: "Ada Example", hero_photo_id: 7 })
  expect(sent("PUT")[0].body).not.toHaveProperty("hero_photo")
})

it("refuses an image over 5 MB before sending it", async () => {
  open("/admin/site")
  const file = new File([new Uint8Array(5 * 1024 * 1024 + 1)], "big.png", { type: "image/png" })

  fireEvent.change(await screen.findByLabelText("Choose an image"), { target: { files: [file] } })

  expect(screen.getByRole("alert").textContent).toContain("larger than 5 MB")
  expect(sent("POST")).toHaveLength(0)
})

it("keeps what was typed when the session ends", async () => {
  answer("PUT /api/admin/site", [401, { detail: "Sign in required" }])
  answer("POST /api/admin/login", [204])
  answer("POST /api/admin/login/code", [204])
  open("/admin/site")

  await screen.findByLabelText("Headline")
  type("Headline", "Unsaved words")
  press("Save site")

  await screen.findByText(/Your session ended/)
  type("Username", "owner")
  type("Password", "secret words")
  press("Continue")
  await screen.findByLabelText(/authenticator app/)
  type(/authenticator app/, "123456")
  press("Sign in")

  await waitFor(() => expect(screen.queryByText(/Your session ended/)).toBeNull())
  expect((screen.getByLabelText("Headline") as HTMLInputElement).value).toBe("Unsaved words")
})

it("signs out", async () => {
  answer("POST /api/admin/logout", [204])
  open("/admin/skills")

  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }))

  expect(await screen.findByRole("heading", { name: "Sign in" })).toBeDefined()
})

it("warns on every admin page while demo content is live", async () => {
  answer("GET /api/admin/demo", [200, { demo: true }])
  open("/admin/site")

  expect(await screen.findByText("Demo content is live")).toBeTruthy()
})

it("drops the warning once a change removes the last demo item", async () => {
  answer("GET /api/admin/demo", [200, { demo: true }], [200, { demo: false }])
  answer("PUT /api/admin/site", [200, site])
  open("/admin/site")
  await screen.findByText("Demo content is live")

  fireEvent.click(await screen.findByRole("button", { name: "Save site" }))

  await waitFor(() => expect(screen.queryByText("Demo content is live")).toBeNull())
})

const stats = {
  start: "2030-03-16",
  end: "2030-03-17",
  days: [
    { day: "2030-03-16", views: 0 },
    { day: "2030-03-17", views: 4 },
  ],
  paths: [{ path: "/projects/demo", views: 4 }],
  referrers: [],
}

it("shows views per day, top pages and referrers for a range", async () => {
  answer("GET /api/admin/stats", [200, stats])
  open("/admin/stats")

  expect(await screen.findByRole("img", { name: /4 in total/ })).toBeDefined()
  expect(screen.getByRole("cell", { name: "/projects/demo" })).toBeDefined()
  expect(screen.getByRole("cell", { name: "Nothing in this period." })).toBeDefined()
  expect((screen.getByLabelText("From") as HTMLInputElement).value).toBe("2030-03-16")
  type("From", "2030-03-01")
  press("Show")

  await waitFor(() => expect(calls.at(-1)?.path).toBe("/api/admin/stats?from=2030-03-01&to=2030-03-17"))
})
