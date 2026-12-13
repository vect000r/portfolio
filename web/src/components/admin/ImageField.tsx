import { useId, useState, type ChangeEvent } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { secondaryButton } from "@/components/admin/styles"
import { inputClass } from "@/components/ui/styles"
import { adminApi, explain, type StoredImage } from "@/lib/admin"

const MAX_BYTES = 5 * 1024 * 1024

type Props = {
  label: string
  value: StoredImage | null
  error?: string
  onChange: (image: StoredImage | null) => void
  onBusy: (busy: boolean) => void
}

export function ImageField({ label, value, error, onChange, onBusy }: Props) {
  const id = useId()
  const [alt, setAlt] = useState(value?.alt ?? "")
  const [problem, setProblem] = useState("")
  const [uploading, setUploading] = useState(false)

  async function choose(event: ChangeEvent<HTMLInputElement>) {
    const input = event.target
    const file = input.files?.[0]
    if (!file) return
    setProblem("")
    if (file.size > MAX_BYTES) {
      setProblem("The image is larger than 5 MB")
      input.value = ""
      return
    }
    setUploading(true)
    onBusy(true)
    try {
      onChange(await adminApi.upload(file, alt))
    } catch (failure) {
      setProblem(explain(failure))
    }
    input.value = ""
    setUploading(false)
    onBusy(false)
  }

  return (
    <fieldset className="rounded-lg border border-border p-4">
      <legend className="px-1 font-bold">{label}</legend>
      {value && <img src={value.url} alt={value.alt} className="mb-3 max-h-40 rounded-lg" />}
      <label htmlFor={`${id}-alt`} className="block">
        Alt text for the next upload
      </label>
      <input
        id={`${id}-alt`}
        className={inputClass}
        value={alt}
        maxLength={255}
        onChange={(event) => setAlt(event.target.value)}
      />
      <label htmlFor={`${id}-file`} className="mt-3 block">
        {value ? "Replace the image" : "Choose an image"}
      </label>
      <input
        id={`${id}-file`}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/gif"
        className={inputClass}
        disabled={uploading}
        onChange={choose}
      />
      <p className="mt-1 text-sm text-mist">JPEG, PNG, WebP or GIF, up to 5 MB and 12 megapixels.</p>
      {uploading && (
        <p role="status" className="text-mist">
          Uploading…
        </p>
      )}
      <ErrorText message={problem || error} />
      {value && (
        <button type="button" className={`mt-3 ${secondaryButton}`} onClick={() => onChange(null)}>
          Remove the image
        </button>
      )}
    </fieldset>
  )
}
