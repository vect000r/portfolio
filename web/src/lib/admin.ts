import { ApiError, request, type Image } from "@/lib/api"

export const SIGNED_OUT = "admin:signed-out"
export const CHANGED = "admin:changed"

export type StoredImage = Image & { id: number }

export type Row = { id: number; order: number; is_demo: boolean } & Record<string, unknown>

export type Values = Record<string, unknown>

export type PostStatus = "draft" | "published"

export type PostListed = {
  id: number
  slug: string
  title: string
  status: PostStatus
  publish_at: string | null
  updated_at: string
  is_demo: boolean
  tags: string[]
}

export type Post = PostListed & {
  summary: string
  body_md: string
  cover_media_id: number | null
  cover: Image | null
}

export type PostWrite = Pick<Post, "title" | "slug" | "summary" | "body_md" | "cover_media_id" | "status" | "publish_at" | "tags">

export type Stats = {
  start: string
  end: string
  days: { day: string; views: number }[]
  paths: { path: string; views: number }[]
  referrers: { host: string; views: number }[]
}

async function call<T>(path: string, options?: Parameters<typeof request>[1]) {
  try {
    const result = await request<T>(`/api/admin${path}`, options)
    if (options?.method && options.method !== "GET") window.dispatchEvent(new Event(CHANGED))
    return result
  } catch (error) {
    if (error instanceof ApiError && error.status === 401 && !path.startsWith("/login")) {
      window.dispatchEvent(new Event(SIGNED_OUT))
    }
    throw error
  }
}

export const adminApi = {
  session: () => call<{ username: string }>("/session"),
  logIn: (username: string, password: string) =>
    call<void>("/login", { method: "POST", body: { username, password } }),
  logInWithCode: (code: string) => call<void>("/login/code", { method: "POST", body: { code } }),
  logOut: () => call<void>("/logout", { method: "POST" }),
  list: (path: string) => call<Row[]>(`/${path}`),
  create: (path: string, body: Values) => call<Row>(`/${path}`, { method: "POST", body }),
  update: (path: string, id: number, body: Values) => call<Row>(`/${path}/${id}`, { method: "PUT", body }),
  remove: (path: string, id: number) => call<void>(`/${path}/${id}`, { method: "DELETE" }),
  reorder: (path: string, ids: number[]) => call<void>(`/${path}/order`, { method: "PUT", body: { ids } }),
  demo: () => call<{ demo: boolean }>("/demo"),
  site: () => call<Values>("/site"),
  saveSite: (body: Values) => call<Values>("/site", { method: "PUT", body }),
  posts: () => call<PostListed[]>("/blog/posts"),
  post: (id: string) => call<Post>(`/blog/posts/${encodeURIComponent(id)}`),
  createPost: (body: PostWrite) => call<Post>("/blog/posts", { method: "POST", body }),
  updatePost: (id: number, body: PostWrite) => call<Post>(`/blog/posts/${id}`, { method: "PUT", body }),
  removePost: (id: number) => call<void>(`/blog/posts/${id}`, { method: "DELETE" }),
  blogTags: () => call<{ name: string; slug: string }[]>("/blog/tags"),
  preview: (body_md: string, signal: AbortSignal) =>
    call<{ body_html: string }>("/blog/preview", { method: "POST", body: { body_md }, signal }),
  stats: (from: string, to: string) => {
    const query = new URLSearchParams()
    if (from) query.set("from", from)
    if (to) query.set("to", to)
    return call<Stats>(`/stats?${query}`)
  },
  upload: (file: File, alt: string) =>
    call<StoredImage>(`/media?alt=${encodeURIComponent(alt)}`, { method: "POST", body: file }),
}

export function explain(error: unknown) {
  if (!(error instanceof ApiError)) return "Something went wrong. Try again."
  if (error.status === 401 && error.message === "Sign in required") return "Sign in again, then retry."
  if (error.retryAfter) {
    const minutes = Math.ceil(error.retryAfter / 60)
    return `${error.message} Wait ${minutes} ${minutes === 1 ? "minute" : "minutes"}.`
  }
  return error.message
}
