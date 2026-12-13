import { motion, useMotionTemplate, useMotionValue } from "motion/react"
import type { PointerEvent, ReactNode } from "react"
import { cn } from "@/lib/utils"

type Props = {
  children: ReactNode
  className?: string
  gradientSize?: number
}

export function MagicCard({ children, className, gradientSize = 260 }: Props) {
  const x = useMotionValue(-gradientSize)
  const y = useMotionValue(-gradientSize)
  const move = (event: PointerEvent<HTMLDivElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    x.set(event.clientX - box.left)
    y.set(event.clientY - box.top)
  }
  const reset = () => {
    x.set(-gradientSize)
    y.set(-gradientSize)
  }
  const edge = useMotionTemplate`linear-gradient(var(--color-background) 0 0) padding-box, radial-gradient(${gradientSize}px circle at ${x}px ${y}px, var(--color-paper), var(--color-orchid), var(--color-border) 100%) border-box`
  const glow = useMotionTemplate`radial-gradient(${gradientSize}px circle at ${x}px ${y}px, var(--color-plum), transparent 100%)`

  return (
    <motion.div
      className={cn("group relative isolate overflow-hidden rounded-3xl border border-transparent", className)}
      onPointerMove={move}
      onPointerLeave={reset}
      style={{ background: edge }}
    >
      <motion.div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-300 group-hover:opacity-100"
        style={{ background: glow }}
      />
      <div className="relative h-full">{children}</div>
    </motion.div>
  )
}
