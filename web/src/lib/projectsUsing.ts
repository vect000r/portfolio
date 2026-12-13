import type { Project } from "@/lib/api"

export function projectsUsing(projects: Project[], skill: string) {
  const wanted = skill.toLowerCase()
  return projects.flatMap((project, index) =>
    project.tags.some((tag) => tag.toLowerCase() === wanted) ? [index] : [],
  )
}
