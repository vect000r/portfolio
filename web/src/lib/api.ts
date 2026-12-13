export type Image = { url: string; width: number; height: number; alt: string }

export type Site = {
  site_title: string
  hero_kicker: string
  hero_headline: string
  hero_lede: string
  hero_photo: Image | null
  about_md: string
  contact_email: string | null
  github_url: string | null
  linkedin_url: string | null
}

export type Project = {
  title: string
  slug: string
  short_description: string
  description: string
  image: Image | null
  live_url: string | null
  github_url: string | null
  tags: string[]
}

export type Skill = { name: string }

export type Experience = {
  company: string
  role: string
  description: string
  start_date: string
  end_date: string | null
  technologies: string[]
  location: string
}

export type Education = {
  school: string
  degree: string
  field_of_study: string
  start_date: string
  end_date: string | null
  description: string
  location: string
}

export class ApiError extends Error {
  readonly status: number
  readonly retryAfter: number | null

  constructor(status: number, message: string, retryAfter: number | null = null) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.retryAfter = retryAfter
  }
}

type Options = {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"
  body?: unknown
  signal?: AbortSignal
}

const CSRF_COOKIE = "__Host-csrf="

function csrfToken() {
  const cookie = document.cookie.split("; ").find((part) => part.startsWith(CSRF_COOKIE))
  return cookie?.slice(CSRF_COOKIE.length)
}

async function errorFrom(response: Response) {
  const payload: unknown = await response.json().catch(() => null)
  const detail = (payload as { detail?: unknown } | null)?.detail
  const retryAfter = response.headers.get("Retry-After")
  return new ApiError(
    response.status,
    typeof detail === "string" ? detail : `The server answered with error ${response.status}.`,
    retryAfter ? Number(retryAfter) : null,
  )
}

export async function request<T>(path: string, { method = "GET", body, signal }: Options = {}): Promise<T> {
  const headers = new Headers({ Accept: "application/json" })
  const token = method === "GET" ? undefined : csrfToken()
  if (token) headers.set("X-CSRF-Token", token)
  let payload: BodyInit | undefined
  if (body instanceof FormData) {
    payload = body
  } else if (body !== undefined) {
    headers.set("Content-Type", "application/json")
    payload = JSON.stringify(body)
  }

  const response = await fetch(path, { method, headers, body: payload, signal }).catch((error: unknown) => {
    if (signal?.aborted) throw error
    throw new ApiError(0, "The server could not be reached.")
  })
  if (!response.ok) throw await errorFrom(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export const api = {
  site: (signal?: AbortSignal) => request<Site>("/api/site", { signal }),
  projects: (signal?: AbortSignal) => request<Project[]>("/api/projects", { signal }),
  project: (slug: string, signal?: AbortSignal) =>
    request<Project>(`/api/projects/${encodeURIComponent(slug)}`, { signal }),
  skills: (signal?: AbortSignal) => request<Skill[]>("/api/skills", { signal }),
  experience: (signal?: AbortSignal) => request<Experience[]>("/api/experience", { signal }),
  education: (signal?: AbortSignal) => request<Education[]>("/api/education", { signal }),
}
