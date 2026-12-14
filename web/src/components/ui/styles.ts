import { cn } from "@/lib/utils"

export const containerClass = "mx-auto w-full max-w-6xl px-5 sm:px-8"

export const inputClass = "w-full rounded-lg border border-orchid bg-background px-3 py-2"

export const haloClass =
  "[text-shadow:0_0_18px_var(--color-background),0_0_6px_var(--color-background)]"

export const tagClass = "rounded-full bg-grape px-3 py-1 text-sm"

const variants = {
  primary: "bg-paper text-background hover:border-orchid hover:bg-orchid",
  secondary: "bg-background hover:bg-grape",
}

export function buttonClass(variant: keyof typeof variants = "primary", className?: string) {
  return cn("inline-block rounded-full border border-paper px-6 py-3 font-bold", variants[variant], className)
}
