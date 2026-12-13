import { Link } from "react-router"
import { HyperText } from "@/components/magicui/hyper-text"
import { MagicCard } from "@/components/magicui/magic-card"
import { Tags } from "@/components/sections/Tags"
import type { Project } from "@/lib/api"
import { cardSpan } from "@/lib/cardSpan"
import { cn } from "@/lib/utils"

const spans = { 1: "md:col-span-1", 2: "md:col-span-2", 3: "md:col-span-3" }

export function ProjectCards({ projects }: { projects: Project[] }) {
  return (
    <ul className="grid gap-5 md:grid-cols-3">
      {projects.map((project, index) => (
        <li key={project.slug} className={spans[cardSpan(index, projects.length)]}>
          <MagicCard className="h-full">
            <article className="relative flex h-full min-h-56 flex-col justify-between gap-8 p-7">
              <div>
                <h3 className={cn(index === 0 && "sm:text-4xl")}>
                  <Link
                    to={`/projects/${project.slug}`}
                    className="group/link after:absolute after:inset-0"
                  >
                    <span className="relative z-10">
                      <HyperText>{project.title}</HyperText>
                    </span>
                  </Link>
                </h3>
                <p className="mt-3 max-w-lg text-mist">{project.short_description}</p>
              </div>
              <Tags tags={project.tags} />
            </article>
          </MagicCard>
        </li>
      ))}
    </ul>
  )
}
