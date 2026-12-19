import type { PostListed } from "@/lib/admin"

export function slugify(title: string) {
  return title
    .toLowerCase()
    .replaceAll("ł", "l")
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+/, "")
    .slice(0, 120)
    .replace(/-+$/, "")
}

export function toLocalInput(iso: string | null) {
  if (!iso) return ""
  const date = new Date(iso)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

export function fromLocalInput(value: string) {
  return value ? new Date(value).toISOString() : null
}

const moment = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" })

export function describePost(post: Pick<PostListed, "status" | "publish_at">, now: number) {
  if (post.status === "draft" || !post.publish_at) return "Draft"
  const date = new Date(post.publish_at)
  return `${date.getTime() > now ? "Scheduled for" : "Published"} ${moment.format(date)}`
}
