import { Fragment, useEffect, useRef } from "react"
import { pressure } from "@/lib/field"
import { TITLE_LINE } from "@/lib/titleLines"
import { useReducedMotion } from "@/lib/useReducedMotion"
import { cn } from "@/lib/utils"

const REST = 450
const PEAK = 900

type Props = { text: string; lines?: string[]; className?: string }

export function PressureName({ text, lines = text.split(" "), className }: Props) {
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
      {lines.map((line, position) => (
        <Fragment key={position}>
          {position > 0 && " "}
          <span
            aria-hidden="true"
            className={cn("block", line.length > TITLE_LINE ? "[overflow-wrap:anywhere]" : "whitespace-nowrap")}
          >
            {Array.from(line, (letter, index) =>
              letter === " " ? (
                " "
              ) : (
                <span key={index} data-letter className="transition-[font-weight] duration-150">
                  {letter}
                </span>
              ),
            )}
          </span>
        </Fragment>
      ))}
    </h1>
  )
}
