import { useEffect, useRef, useState } from "react"
import { useReducedMotion } from "@/lib/useReducedMotion"

const GLYPHS = "#%@*+=:-<>/"

export function HyperText({ children, duration = 600 }: { children: string; duration?: number }) {
  const [scrambled, setShown] = useState<string | null>(null)
  const frame = useRef(0)
  const still = useReducedMotion()

  useEffect(() => () => cancelAnimationFrame(frame.current), [])

  const scramble = () => {
    if (still) return
    cancelAnimationFrame(frame.current)
    const start = performance.now()
    const step = (now: number) => {
      const settled = ((now - start) / duration) * children.length
      setShown(
        Array.from(children, (letter, index) =>
          letter === " " || index < settled ? letter : GLYPHS[Math.floor(Math.random() * GLYPHS.length)],
        ).join(""),
      )
      if (settled < children.length) frame.current = requestAnimationFrame(step)
      else setShown(null)
    }
    frame.current = requestAnimationFrame(step)
  }

  return (
    <span className="relative inline-block" onPointerEnter={scramble}>
      <span className="sr-only">{children}</span>
      <span aria-hidden="true" className="invisible">
        {children}
      </span>
      <span aria-hidden="true" className="absolute inset-0 overflow-hidden whitespace-nowrap underline-offset-[0.25em] group-hover/link:underline">
        {scrambled ?? children}
      </span>
    </span>
  )
}
