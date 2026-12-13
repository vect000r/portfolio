import { useId, type ReactNode } from "react"
import { containerClass } from "@/components/ui/styles"
import { cn } from "@/lib/utils"

type Props = {
  id?: string
  title: string
  intro?: string
  children: ReactNode
  className?: string
}

export function Section({ id, title, intro, children, className }: Props) {
  const titleId = useId()
  return (
    <section id={id} aria-labelledby={titleId} className={cn(containerClass, "py-20 sm:py-28", className)}>
      <h2 id={titleId}>{title}</h2>
      {intro && <p className="mt-4 max-w-md text-mist">{intro}</p>}
      <div className="mt-10">{children}</div>
    </section>
  )
}
