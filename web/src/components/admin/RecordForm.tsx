import { useId, useState, type FormEvent } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { toBody, toState, type Field } from "@/components/admin/fields"
import { ImageField } from "@/components/admin/ImageField"
import { primaryButton, secondaryButton } from "@/components/admin/styles"
import { inputClass } from "@/components/ui/styles"
import { explain, type Values } from "@/lib/admin"
import { ApiError } from "@/lib/api"

type Props = {
  fields: Field[]
  initial: Values
  submitLabel: string
  onSubmit: (body: Values) => Promise<void>
  onCancel?: () => void
}

export function RecordForm({ fields, initial, submitLabel, onSubmit, onCancel }: Props) {
  const id = useId()
  const [state, setState] = useState(() => toState(fields, initial))
  const [problem, setProblem] = useState("")
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const [uploads, setUploads] = useState(0)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setProblem("")
    setErrors({})
    try {
      await onSubmit(toBody(fields, state))
    } catch (failure) {
      const found = failure instanceof ApiError ? failure.fields : {}
      setErrors(found)
      const marked = fields.some((field) => found[field.name])
      setProblem(marked ? "Check the marked fields." : explain(failure))
    }
    setSaving(false)
  }

  function setText(name: string, value: string) {
    setState((current) => ({ ...current, text: { ...current.text, [name]: value } }))
  }

  return (
    <form onSubmit={submit} className="flex max-w-xl flex-col gap-4">
      {fields.map((field) => {
        if (field.kind === "image") {
          return (
            <ImageField
              key={field.name}
              label={field.label}
              value={state.images[field.name]}
              error={errors[field.name]}
              onChange={(image) =>
                setState((current) => ({ ...current, images: { ...current.images, [field.name]: image } }))
              }
              onBusy={(busy) => setUploads((count) => count + (busy ? 1 : -1))}
            />
          )
        }
        const inputId = `${id}-${field.name}`
        const notes = [field.hint && `${inputId}-hint`, errors[field.name] && `${inputId}-error`]
        const shared = {
          id: inputId,
          className: inputClass,
          value: state.text[field.name],
          required: field.required,
          maxLength: field.maxLength,
          "aria-invalid": Boolean(errors[field.name]),
          "aria-describedby": notes.filter(Boolean).join(" ") || undefined,
        }
        return (
          <div key={field.name}>
            <label htmlFor={inputId} className="block">
              {field.label}
              {field.required && " (required)"}
            </label>
            {field.kind === "textarea" ? (
              <textarea {...shared} rows={6} onChange={(event) => setText(field.name, event.target.value)} />
            ) : (
              <input
                {...shared}
                type={field.kind === "tags" ? "text" : (field.kind ?? "text")}
                onChange={(event) => setText(field.name, event.target.value)}
              />
            )}
            {field.hint && (
              <p id={`${inputId}-hint`} className="mt-1 text-sm text-mist">
                {field.hint}
              </p>
            )}
            <ErrorText id={`${inputId}-error`} message={errors[field.name]} />
          </div>
        )
      })}
      <ErrorText message={problem} />
      <div className="flex flex-wrap gap-3">
        <button type="submit" className={primaryButton} disabled={saving || uploads > 0}>
          {saving ? "Saving…" : submitLabel}
        </button>
        {onCancel && (
          <button type="button" className={secondaryButton} onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}
