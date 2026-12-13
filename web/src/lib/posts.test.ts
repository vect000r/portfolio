import { expect, it } from "vitest"
import { describePost, fromLocalInput, slugify, toLocalInput } from "@/lib/posts"

it("makes a tidy address name, Polish letters included", () => {
  expect(slugify("  Zażółć gęślą jaźń: Łódź & C++!  ")).toBe("zazolc-gesla-jazn-lodz-c")
  expect(slugify("!!!")).toBe("")
  expect(slugify(`${"a".repeat(119)} b`)).toBe("a".repeat(119))
})

it("round-trips the publish time through the local input", () => {
  const iso = "2026-03-01T12:30:00.000Z"

  expect(fromLocalInput(toLocalInput(iso))).toBe(iso)
  expect(toLocalInput(null)).toBe("")
  expect(fromLocalInput("")).toBeNull()
})

it("tells drafts, scheduled and published posts apart", () => {
  const now = Date.parse("2026-06-01T00:00:00Z")

  expect(describePost({ status: "draft", publish_at: null }, now)).toBe("Draft")
  expect(describePost({ status: "published", publish_at: "2026-07-01T00:00:00Z" }, now)).toMatch(/^Scheduled for /)
  expect(describePost({ status: "published", publish_at: "2026-05-01T00:00:00Z" }, now)).toMatch(/^Published /)
})
