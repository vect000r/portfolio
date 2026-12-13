import { ResourceView } from "@/components/sections/ResourceView"
import { Timeline } from "@/components/sections/Timeline"
import { containerClass } from "@/components/ui/styles"
import type { Education, Experience } from "@/lib/api"
import { period } from "@/lib/dates"
import type { Resource } from "@/lib/useResource"
import { cn } from "@/lib/utils"

const heading = "mb-8 text-[clamp(2rem,4vw,2.75rem)]"

function place(name: string, location: string) {
  return [name, location].filter(Boolean).join(", ")
}

type Props = {
  experience: Resource<Experience[]>
  education: Resource<Education[]>
}

export function History({ experience, education }: Props) {
  return (
    <section
      id="experience"
      aria-label="Experience and education"
      className={cn(containerClass, "grid gap-16 py-20 sm:py-28 md:grid-cols-2")}
    >
      <div>
        <h2 className={heading}>Experience</h2>
        <ResourceView resource={experience} empty="No experience listed yet.">
          {(items) => (
            <Timeline
              entries={items.map((item) => ({
                dates: period(item.start_date, item.end_date),
                title: item.role,
                place: place(item.company, item.location),
                note: item.description,
                tags: item.technologies,
              }))}
            />
          )}
        </ResourceView>
      </div>
      <div>
        <h2 className={heading}>Education</h2>
        <ResourceView resource={education} empty="No education listed yet.">
          {(items) => (
            <Timeline
              entries={items.map((item) => ({
                dates: period(item.start_date, item.end_date),
                title: [item.degree, item.field_of_study].filter(Boolean).join(", "),
                place: place(item.school, item.location),
                note: item.description,
              }))}
            />
          )}
        </ResourceView>
      </div>
    </section>
  )
}
