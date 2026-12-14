import { useCallback } from "react"
import { useParams } from "react-router"
import { NotFoundPage } from "@/app/NotFoundPage"
import { PageHero } from "@/components/layout/PageHero"
import { PageMeta } from "@/components/layout/PageMeta"
import { Section } from "@/components/layout/Section"
import { ProjectCards } from "@/components/sections/ProjectCards"
import { Tags } from "@/components/sections/Tags"
import { LoadError, Loading } from "@/components/ui/Status"
import { buttonClass } from "@/components/ui/styles"
import { api, ApiError, type Project } from "@/lib/api"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"

const back = { to: "/#projects", label: "All projects" }
const MORE_SHOWN = 2

function MoreProjects({ current }: { current: string }) {
  const projects = useResource(api.projects)
  if (projects.status !== "ready") return null
  const at = projects.data.findIndex((project) => project.slug === current)
  const others = [...projects.data.slice(at + 1), ...projects.data.slice(0, Math.max(at, 0))].slice(0, MORE_SHOWN)
  if (others.length === 0) return null

  return (
    <Section title="More projects">
      <ProjectCards projects={others} />
    </Section>
  )
}

function Details({ project }: { project: Project }) {
  useTitle(project.title)

  return (
    <>
      <article>
        <PageMeta
          title={project.title}
          description={project.short_description}
          path={`/projects/${project.slug}`}
          image={project.image?.url ?? "/og.png"}
        />
        <PageHero title={project.title} back={back}>
          <p className="mt-8 max-w-xl text-xl leading-snug font-bold sm:text-2xl">{project.short_description}</p>
          <div className="mt-6 [text-shadow:none]">
            <Tags tags={project.tags} />
          </div>
          <div className="mt-8 flex flex-wrap gap-3 [text-shadow:none]">
            {project.live_url && (
              <a href={project.live_url} rel="noopener noreferrer" className={buttonClass("primary")}>
                Open the live site
              </a>
            )}
            {project.github_url && (
              <a href={project.github_url} rel="noopener noreferrer" className={buttonClass("secondary")}>
                Read the code on GitHub
              </a>
            )}
          </div>
        </PageHero>
        {(project.image || project.description) && (
          <Section title="About the project">
            {project.image && (
              <img
                src={project.image.url}
                alt={project.image.alt}
                width={project.image.width}
                height={project.image.height}
                className="h-auto w-full max-w-4xl rounded-3xl border border-border"
              />
            )}
            {project.description && (
              <p className="mt-10 max-w-xl text-lg leading-[1.7] whitespace-pre-line first:mt-0">
                {project.description}
              </p>
            )}
          </Section>
        )}
      </article>
      <MoreProjects current={project.slug} />
    </>
  )
}

export function ProjectPage() {
  const { slug = "" } = useParams()
  const load = useCallback((signal: AbortSignal) => api.project(slug, signal), [slug])
  const project = useResource(load)

  if (project.status === "error" && project.error instanceof ApiError && project.error.status === 404) {
    return <NotFoundPage />
  }
  if (project.status === "ready") return <Details project={project.data} />

  return (
    <PageHero back={back}>{project.status === "loading" ? <Loading /> : <LoadError />}</PageHero>
  )
}
