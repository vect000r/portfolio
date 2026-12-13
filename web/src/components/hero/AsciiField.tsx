import { useEffect, useRef } from "react"
import { drift, glyphFor, pressure, rippleAt, RIPPLE_LIFE, type Point, type Ripple } from "@/lib/field"
import { useReducedMotion } from "@/lib/useReducedMotion"

type Props = {
  className?: string
  cell?: number
  density?: (u: number, v: number) => number
}

const FRAME_MS = 1000 / 40

export function AsciiField({ className, cell = 16, density }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const still = useReducedMotion()

  useEffect(() => {
    const canvas = canvasRef.current
    const context = canvas?.getContext("2d")
    if (!canvas || !context) return
    const host = canvas.parentElement!
    const styles = getComputedStyle(document.documentElement)
    const [dim, mid, hot] = ["grape", "orchid", "paper"].map((name) =>
      styles.getPropertyValue(`--color-${name}`).trim(),
    )
    let width = 0
    let height = 0
    let pointer: Point | null = null
    let ripples: Ripple[] = []
    let frame = 0
    let last = 0
    let visible = true

    const draw = (time: number) => {
      context.clearRect(0, 0, width, height)
      context.font = `600 ${cell - 2}px "Anybody Variable", monospace`
      context.textAlign = "center"
      context.textBaseline = "middle"
      for (let y = cell / 2; y < height; y += cell) {
        for (let x = cell / 2; x < width; x += cell * 0.8) {
          const at = { x, y }
          const push = pressure(at, pointer)
          const wave = ripples.reduce((sum, ripple) => sum + rippleAt(at, ripple), 0)
          const base = density
            ? density(x / width, y / height) + drift(at, time) * 0.18
            : drift(at, time) * 0.55
          const level = base + push * 0.85 + wave * 0.6
          const glyph = glyphFor(level)
          if (glyph === " ") continue
          let offsetX = 0
          let offsetY = 0
          if (pointer && push > 0) {
            const angle = Math.atan2(y - pointer.y, x - pointer.x)
            offsetX = Math.cos(angle) * push * cell * 1.6
            offsetY = Math.sin(angle) * push * cell * 1.6
          }
          context.fillStyle = level > 0.8 ? hot : level > 0.42 ? mid : dim
          context.fillText(glyph, x + offsetX, y + offsetY)
        }
      }
    }

    const tick = (now: number) => {
      frame = requestAnimationFrame(tick)
      if (!visible || now - last < FRAME_MS) return
      const elapsed = Math.min((now - last) / 1000, 0.1)
      last = now
      ripples = ripples
        .map((ripple) => ({ ...ripple, age: ripple.age + elapsed }))
        .filter((ripple) => ripple.age < RIPPLE_LIFE)
      draw(now / 1000)
    }

    const resize = () => {
      const box = canvas.getBoundingClientRect()
      const ratio = Math.min(window.devicePixelRatio || 1, 2)
      width = box.width
      height = box.height
      canvas.width = Math.round(width * ratio)
      canvas.height = Math.round(height * ratio)
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
      draw(still ? 2 : last / 1000)
    }

    const locate = (event: PointerEvent) => {
      const box = canvas.getBoundingClientRect()
      return { x: event.clientX - box.left, y: event.clientY - box.top }
    }
    const move = (event: PointerEvent) => {
      pointer = locate(event)
    }
    const leave = () => {
      pointer = null
    }
    const press = (event: PointerEvent) => {
      ripples = [...ripples.slice(-4), { ...locate(event), age: 0 }]
      pointer = locate(event)
    }

    const sizes = new ResizeObserver(resize)
    sizes.observe(canvas)
    const views = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
    })
    views.observe(canvas)
    document.fonts.ready.then(resize)

    if (!still) {
      host.addEventListener("pointermove", move)
      host.addEventListener("pointerdown", press)
      host.addEventListener("pointerleave", leave)
      host.addEventListener("pointercancel", leave)
      frame = requestAnimationFrame(tick)
    }

    return () => {
      cancelAnimationFrame(frame)
      sizes.disconnect()
      views.disconnect()
      host.removeEventListener("pointermove", move)
      host.removeEventListener("pointerdown", press)
      host.removeEventListener("pointerleave", leave)
      host.removeEventListener("pointercancel", leave)
    }
  }, [cell, density, still])

  return <canvas ref={canvasRef} aria-hidden="true" className={className} />
}
