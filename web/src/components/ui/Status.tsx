export function Loading() {
  return (
    <p role="status" className="text-mist">
      Loading…
    </p>
  )
}

export function LoadError() {
  return (
    <p role="alert">This part could not be loaded. Reload the page to try again.</p>
  )
}
