import type { ReactNode } from "react"
import { Link } from "react-router"
import { AsciiField } from "@/components/hero/AsciiField"
import { PressureName } from "@/components/hero/PressureName"
import { containerClass, haloClass } from "@/components/ui/styles"
import { titleLines } from "@/lib/titleLines"
import { cn } from "@/lib/utils"

type Props = {
  title?: string
  back?: { to: string; label: string }
  children?: ReactNode
}

export function PageHero({ title, back, children }: Props) {
  return (
    <div className="relative isolate touch-pan-y overflow-hidden border-b border-border">
      <AsciiField className="absolute inset-0 -z-10 h-full w-full" />
      <div className={cn(containerClass, haloClass, "pt-28 pb-16 sm:pt-36 sm:pb-20")}>
        {back && (
          <p className="mb-8">
            <Link to={back.to} className="text-orchid underline">
              {back.label}
            </Link>
          </p>
        )}
        {title && (
          <PressureName
            text={title}
            lines={titleLines(title)}
            className="text-[clamp(2.25rem,8vw,6.5rem)] leading-[0.95] font-[450]"
          />
        )}
        {children}
      </div>
    </div>
  )
}
