import { expect, it } from "vitest"
import { titleLines } from "./titleLines"

it("fills each line with whole words", () => {
  expect(titleLines("Demo post: SQLite is enough")).toEqual(["Demo post:", "SQLite is", "enough"])
  expect(titleLines("Demo Board")).toEqual(["Demo Board"])
})

it("gives a long word a line of its own", () => {
  expect(titleLines("On internationalisation today")).toEqual(["On", "internationalisation", "today"])
})
