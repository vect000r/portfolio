import { useEffect, useState } from "react"

export type Resource<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "error"; error: unknown }

type Loader<T> = (signal: AbortSignal) => Promise<T>

export function useResource<T>(load: Loader<T>): Resource<T> {
  const [result, setResult] = useState<{ load: Loader<T>; resource: Resource<T> } | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    const settle = (resource: Resource<T>) => {
      if (!controller.signal.aborted) setResult({ load, resource })
    }
    load(controller.signal).then(
      (data) => settle({ status: "ready", data }),
      (error: unknown) => settle({ status: "error", error }),
    )
    return () => controller.abort()
  }, [load])

  return result?.load === load ? result.resource : { status: "loading" }
}
