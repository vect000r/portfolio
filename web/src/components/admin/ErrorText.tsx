export function ErrorText({ id, message }: { id?: string; message: string | undefined }) {
  if (!message) return null
  return (
    <p id={id} role="alert" className="mt-1">
      Error: {message}
    </p>
  )
}
