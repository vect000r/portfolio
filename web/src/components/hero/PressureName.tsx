import { useEffect, useRef } from "react"
import { pressure } from "@/lib/field"
import { useReducedMotion } from "@/lib/useReducedMotion"

const REST = 450
const PEAK = 900

export function PressureName({ text, className }: { text: string; className?: string }) {
  const ref = useRef<HTMLHeadingElement>(null)
  const still = useReducedMotion()

  useEffect(() => {
    if (still) return
    const letters = Array.from(ref.current!.querySelectorAll<HTMLElement>("[data-letter]"))
    const move = (event: PointerEvent) => {
      const pointer = { x: event.clientX, y: event.clientY }
      for (const letter of letters) {
        const box = letter.getBoundingClientRect()
        const centre = { x: box.left + box.width / 2, y: box.top + box.height / 2 }
        const weight = REST + (PEAK - REST) * pressure(centre, pointer, 260)
        letter.style.fontWeight = String(Math.round(weight))
      }
    }
    window.addEventListener("pointermove", move)
    return () => {
      window.removeEventListener("pointermove", move)
      for (const letter of letters) letter.style.fontWeight = ""
    }
  }, [still, text])

  return (
    <h1 ref={ref} className={className} aria-label={text}>
      {text.split(" ").map((word, position) => (
        <span key={position} aria-hidden="true" className="block whitespace-nowrap">
          {Array.from(word).map((letter, index) => (
            <span key={index} data-letter className="transition-[font-weight] duration-150">
              {letter}
            </span>
          ))}
        </span>
      ))}
    </h1>
  )
}
