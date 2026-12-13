import { fireEvent, render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { vi } from "vitest"
import { App } from "@/app/App"

type Call = { method: string; path: string; body: unknown; headers: Headers }
type Reply = [number, unknown?, Record<string, string>?]

const calls: Call[] = []
let replies: Record<string, Reply[]> = {}

export function answer(route: string, ...queue: Reply[]) {
  replies[route] = queue
}

export function serveAdmin(initial: Record<string, Reply[]>) {
  calls.length = 0
  replies = initial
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
}

export function open(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

export const type = (label: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })

export const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }))

export const sent = (method: string) => calls.filter((call) => call.method === method)
