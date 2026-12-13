import { motion } from "motion/react"
import { useEffect, useId, useState, type RefObject } from "react"
import { useReducedMotion } from "@/lib/useReducedMotion"

type Props = {
  containerRef: RefObject<HTMLElement | null>
  fromId: string
  toId: string
  duration?: number
  delay?: number
}

export function AnimatedBeam({ containerRef, fromId, toId, duration = 2.4, delay = 0 }: Props) {
  const id = useId()
  const still = useReducedMotion()
  const [shape, setShape] = useState({ d: "", width: 0, height: 0, x1: 0, x2: 0 })

  useEffect(() => {
    const container = containerRef.current
    const from = document.getElementById(fromId)
    const to = document.getElementById(toId)
    if (!container || !from || !to) return
    const update = () => {
      const box = container.getBoundingClientRect()
      const a = from.getBoundingClientRect()
      const b = to.getBoundingClientRect()
      const x1 = a.right - box.left
      const y1 = a.top - box.top + a.height / 2
      const x2 = b.left - box.left
      const y2 = b.top - box.top + b.height / 2
      const bend = (x2 - x1) / 2
      setShape({
        d: `M ${x1},${y1} C ${x1 + bend},${y1} ${x2 - bend},${y2} ${x2},${y2}`,
        width: box.width,
        height: box.height,
        x1,
        x2,
      })
    }
    const observer = new ResizeObserver(update)
    observer.observe(container)
    update()
    return () => observer.disconnect()
  }, [containerRef, fromId, toId])

  const span = shape.x2 - shape.x1

  return (
    <svg
      aria-hidden="true"
      fill="none"
      width={shape.width}
      height={shape.height}
      className="pointer-events-none absolute top-0 left-0"
    >
      <path d={shape.d} stroke={still ? "var(--color-orchid)" : "var(--color-grape)"} strokeWidth={2} />
      {!still && (
        <>
          <path d={shape.d} stroke={`url(#${id})`} strokeWidth={3} strokeLinecap="round" />
          <defs>
            <motion.linearGradient
              id={id}
              gradientUnits="userSpaceOnUse"
              y1={0}
              y2={0}
              initial={{ x1: shape.x1 - span, x2: shape.x1 }}
              animate={{ x1: [shape.x1 - span, shape.x2], x2: [shape.x1, shape.x2 + span] }}
              transition={{ duration, delay, repeat: Infinity, ease: "linear" }}
            >
              <stop stopColor="var(--color-orchid)" stopOpacity={0} />
              <stop offset="50%" stopColor="var(--color-paper)" />
              <stop offset="100%" stopColor="var(--color-orchid)" stopOpacity={0} />
            </motion.linearGradient>
          </defs>
        </>
      )}
    </svg>
  )
}
