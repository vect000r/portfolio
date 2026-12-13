import { useId, useRef, useState } from "react"
import { AnimatedBeam } from "@/components/magicui/animated-beam"
import type { Project, Skill } from "@/lib/api"
import { projectsUsing } from "@/lib/projectsUsing"
import { cn } from "@/lib/utils"

export function SkillWiring({ skills, projects }: { skills: Skill[]; projects: Project[] }) {
  const containerRef = useRef<HTMLDivElement>(null)
  const id = useId()
  const [chosen, setActive] = useState(0)
  const active = Math.min(chosen, skills.length - 1)
  const skill = skills[active].name
  const used = projectsUsing(projects, skill)

  return (
    <div ref={containerRef} className="relative flex items-stretch justify-between gap-10">
      {used.map((index, order) => (
        <AnimatedBeam
          key={`${active}-${index}`}
          containerRef={containerRef}
          fromId={`${id}skill-${active}`}
          toId={`${id}project-${index}`}
          delay={order * 0.3}
        />
      ))}
      <ul aria-label="Skills" className="relative z-10 flex w-36 flex-col justify-between gap-3 sm:w-56">
        {skills.map(({ name }, index) => (
          <li key={name}>
            <button
              id={`${id}skill-${index}`}
              type="button"
              aria-pressed={index === active}
              onClick={() => setActive(index)}
              onPointerEnter={(event) => event.pointerType === "mouse" && setActive(index)}
              onFocus={() => setActive(index)}
              className={cn(
                "w-full cursor-pointer rounded-full border px-4 py-3 text-left font-bold break-words",
                index === active ? "border-paper bg-paper text-background" : "border-border bg-background",
              )}
            >
              {name}
            </button>
          </li>
        ))}
      </ul>
      {projects.length > 0 && (
        <ul aria-label="Projects by skill" className="relative z-10 flex w-40 flex-col justify-around gap-4 sm:w-72">
          {projects.map((project, index) => (
            <li
              key={project.slug}
              id={`${id}project-${index}`}
              className={cn(
                "rounded-2xl border px-4 py-3 leading-snug break-words",
                used.includes(index)
                  ? "border-orchid bg-plum text-paper"
                  : "border-border bg-background text-mist",
              )}
            >
              {project.title}
              {used.includes(index) && <span className="sr-only">, uses {skill}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
