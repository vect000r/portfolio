import { cleanup, render, screen } from "@testing-library/react"
import { afterEach, expect, it } from "vitest"
import { App } from "./App"

afterEach(cleanup)

it("renders the placeholder page with one main heading", () => {
  render(<App />)

  expect(screen.getByRole("main")).toBeDefined()
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Portfolio")
})
