import { cleanup } from "@testing-library/react"
import { afterEach, beforeEach, vi } from "vitest"
import { setReducedMotion } from "./motion"

class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}

beforeEach(() => {
  vi.stubGlobal("ResizeObserver", ResizeObserverStub)
  setReducedMotion(false)
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})
