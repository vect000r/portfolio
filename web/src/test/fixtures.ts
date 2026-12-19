import { vi } from "vitest"
import type { Education, Experience, Post, Project, Site, Skill, TagCount } from "@/lib/api"

export const site: Site = {
  site_title: "Ada Example",
  hero_kicker: "Demo kicker",
  hero_headline: "I build things.",
  hero_lede: "Demo lede.",
  hero_photo: null,
  about_md: "",
  contact_email: null,
  github_url: null,
  linkedin_url: null,
}

export const project: Project = {
  title: "Demo Board",
  slug: "demo-board",
  short_description: "An example dashboard.",
  description: "First line.\nSecond line.",
  description_html: "<p>First line.\nSecond line.</p>",
  image: null,
  live_url: "https://example.com",
  github_url: null,
  tags: ["python"],
}

export const projects: Project[] = [
  project,
  { ...project, title: "Demo Tide", slug: "demo-tide", tags: ["React"] },
]

export const skills: Skill[] = [{ name: "Python" }, { name: "React" }]

export const experience: Experience[] = [
  {
    company: "Example Labs",
    role: "Demo developer",
    description: "Demo entry.",
    start_date: "2024-03-01",
    end_date: null,
    technologies: ["Python", "SQLite"],
    location: "Remote",
  },
]

export const education: Education[] = [
  {
    school: "Example University",
    degree: "BSc",
    field_of_study: "Computing",
    start_date: "2019-10-01",
    end_date: "2022-06-30",
    description: "",
    location: "",
  },
]

export const post: Post = {
  slug: "first-post",
  title: "Demo post",
  summary: "What the demo post is about.",
  publish_at: "2026-03-05T10:00:00Z",
  cover: null,
  tags: [{ name: "Python", slug: "python" }],
  reading_minutes: 3,
  body_html: "<h2>Part one</h2><p>Body text.</p>",
}

export const tags: TagCount[] = [{ name: "Python", slug: "python", posts: 1 }]

export const content: Record<string, unknown> = {
  "/api/site": site,
  "/api/projects": projects,
  "/api/projects/demo-board": project,
  "/api/skills": skills,
  "/api/experience": experience,
  "/api/education": education,
  "/api/blog/posts": { items: [post], page: 1, pages: 1, total: 1 },
  "/api/blog/posts/first-post": post,
  "/api/blog/tags": tags,
}

export function serve(responses: Record<string, unknown> = content) {
  vi.stubGlobal("fetch", (path: string) =>
    Promise.resolve(
      path in responses
        ? Response.json(responses[path])
        : Response.json({ detail: "Project not found" }, { status: 404 }),
    ),
  )
}
