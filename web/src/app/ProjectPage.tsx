import { useCallback } from "react"
import { Link, useParams } from "react-router"
import { NotFoundPage } from "@/app/NotFoundPage"
import { PageMeta } from "@/components/layout/PageMeta"
import { Tags } from "@/components/sections/Tags"
import { LoadError, Loading } from "@/components/ui/Status"
import { buttonClass, containerClass } from "@/components/ui/styles"
import { api, ApiError, type Project } from "@/lib/api"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"
import { cn } from "@/lib/utils"

function Details({ project }: { project: Project }) {
  useTitle(project.title)

  return (
    <article className="max-w-xl">
      <PageMeta
        title={project.title}
        description={project.short_description}
        path={`/projects/${project.slug}`}
        image={project.image?.url ?? "/og.png"}
      />
      <h1>{project.title}</h1>
      <p className="mt-6 text-xl font-bold">{project.short_description}</p>
      {project.image && (
        <img
          src={project.image.url}
          alt={project.image.alt}
          width={project.image.width}
          height={project.image.height}
          className="mt-8 h-auto w-full rounded-2xl"
        />
      )}
      {project.description && (
        <p className="mt-8 text-lg leading-[1.7] whitespace-pre-line">{project.description}</p>
      )}
      <div className="mt-8">
        <Tags tags={project.tags} />
      </div>
      <div className="mt-8 flex flex-wrap gap-3">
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
    </article>
  )
}

export function ProjectPage() {
  const { slug = "" } = useParams()
  const load = useCallback((signal: AbortSignal) => api.project(slug, signal), [slug])
  const project = useResource(load)

  if (project.status === "error" && project.error instanceof ApiError && project.error.status === 404) {
    return <NotFoundPage />
  }

  return (
    <div className={cn(containerClass, "py-20")}>
      <p className="mb-8">
        <Link to="/#projects" className="text-orchid underline">
          All projects
        </Link>
      </p>
      {project.status === "loading" && <Loading />}
      {project.status === "error" && <LoadError />}
      {project.status === "ready" && <Details project={project.data} />}
    </div>
  )
}
