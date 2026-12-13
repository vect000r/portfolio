import { describe, expect, it, vi } from "vitest"
import { api, ApiError, request } from "./api"

function respond(response: Response) {
  const fetch = vi.fn<typeof globalThis.fetch>(() => Promise.resolve(response))
  vi.stubGlobal("fetch", fetch)
  return fetch
}

function sent(fetch: ReturnType<typeof respond>) {
  const [path, init] = fetch.mock.calls[0]
  return { path, ...init, headers: new Headers(init?.headers) }
}

function withCsrfCookie() {
  vi.spyOn(document, "cookie", "get").mockReturnValue("other=1; __Host-csrf=token-123")
}

describe("request", () => {
  it("reads public data without a CSRF header", async () => {
    withCsrfCookie()
    const fetch = respond(Response.json([{ name: "Demo skill" }]))

    await expect(api.skills()).resolves.toEqual([{ name: "Demo skill" }])
    expect(sent(fetch).path).toBe("/api/skills")
    expect(sent(fetch).headers.has("X-CSRF-Token")).toBe(false)
  })

  it("sends JSON writes with the CSRF token from the cookie", async () => {
    withCsrfCookie()
    const fetch = respond(new Response(null, { status: 204 }))

    await expect(request("/api/admin/logout", { method: "POST", body: { a: 1 } })).resolves.toBeUndefined()
    expect(sent(fetch).headers.get("X-CSRF-Token")).toBe("token-123")
    expect(sent(fetch).headers.get("Content-Type")).toBe("application/json")
    expect(sent(fetch).body).toBe('{"a":1}')
  })

  it("lets the browser set the content type of uploads", async () => {
    const fetch = respond(Response.json({}))
    const form = new FormData()

    await request("/api/admin/media", { method: "POST", body: form })

    expect(sent(fetch).body).toBe(form)
    expect(sent(fetch).headers.has("Content-Type")).toBe(false)
  })

  it("encodes the project slug", async () => {
    const fetch = respond(Response.json({}))

    await api.project("a/b?c")

    expect(sent(fetch).path).toBe("/api/projects/a%2Fb%3Fc")
  })

  it("reports the server's reason and waiting time", async () => {
    respond(Response.json({ detail: "Too many failed attempts." }, { status: 429, headers: { "Retry-After": "60" } }))

    await expect(api.site()).rejects.toMatchObject({
      status: 429,
      message: "Too many failed attempts.",
      retryAfter: 60,
    })
  })

  it("still explains an error without a readable body", async () => {
    respond(new Response("<html>", { status: 502 }))

    await expect(api.site()).rejects.toThrow("error 502")
  })

  it("turns a network failure into an API error", async () => {
    vi.stubGlobal("fetch", () => Promise.reject(new TypeError("offline")))

    await expect(api.site()).rejects.toBeInstanceOf(ApiError)
  })
})
