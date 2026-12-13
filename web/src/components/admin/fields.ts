import type { StoredImage, Values } from "@/lib/admin"

export type Field = {
  name: string
  label: string
  kind?: "textarea" | "url" | "email" | "date" | "tags" | "image"
  required?: boolean
  maxLength?: number
  hint?: string
  preview?: string
}

export type FormState = {
  text: Record<string, string>
  images: Record<string, StoredImage | null>
}

export function toState(fields: Field[], source: Values): FormState {
  const state: FormState = { text: {}, images: {} }
  for (const field of fields) {
    const value = source[field.name]
    if (field.kind === "image") {
      const preview = source[field.preview ?? ""] as Omit<StoredImage, "id"> | null | undefined
      state.images[field.name] = typeof value === "number" && preview ? { ...preview, id: value } : null
    } else if (field.kind === "tags") {
      state.text[field.name] = ((value as string[] | undefined) ?? []).join(", ")
    } else {
      state.text[field.name] = typeof value === "string" ? value : ""
    }
  }
  return state
}

export function toBody(fields: Field[], state: FormState): Values {
  return Object.fromEntries(
    fields.map((field) => {
      if (field.kind === "image") return [field.name, state.images[field.name]?.id ?? null]
      const text = state.text[field.name]
      if (field.kind === "tags") {
        return [field.name, text.split(",").map((tag) => tag.trim()).filter(Boolean)]
      }
      if (field.kind === "date") return [field.name, text || null]
      return [field.name, text]
    }),
  )
}
