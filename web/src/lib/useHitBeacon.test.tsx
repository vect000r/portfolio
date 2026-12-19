import { fireEvent, render, screen } from "@testing-library/react"
import { StrictMode } from "react"
import { Link, MemoryRouter } from "react-router"
import { afterEach, expect, it, vi } from "vitest"
import { useHitBeacon } from "@/lib/useHitBeacon"

const paths = ["/?tag=a", "/admin", "/admin/stats", "/projects/demo"]

function Probe() {
  useHitBeacon()
  return paths.map((path) => (
    <Link key={path} to={path}>
      {path}
    </Link>
  ))
}

afterEach(() => {
  Reflect.deleteProperty(navigator, "sendBeacon")
})

it("reports each public page once and never an admin page", () => {
  const beacon = vi.fn<(url: string, body: string) => boolean>(() => true)
  Object.defineProperty(navigator, "sendBeacon", { value: beacon, configurable: true })
  vi.spyOn(document, "referrer", "get").mockReturnValue("https://news.example.com/item")
  render(
    <StrictMode>
      <MemoryRouter initialEntries={["/?utm=x"]}>
        <Probe />
      </MemoryRouter>
    </StrictMode>,
  )

  for (const path of paths) fireEvent.click(screen.getByRole("link", { name: path }))

  expect(beacon.mock.calls.map(([url, body]) => [url, JSON.parse(body) as unknown])).toEqual([
    ["/api/stats/hit", { path: "/", referrer: "https://news.example.com/item" }],
    ["/api/stats/hit", { path: "/projects/demo", referrer: "" }],
  ])
})
