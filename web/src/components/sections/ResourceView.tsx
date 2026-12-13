import type { ReactNode } from "react"
import { LoadError, Loading } from "@/components/ui/Status"
import type { Resource } from "@/lib/useResource"

type Props<T> = {
  resource: Resource<T[]>
  empty: string
  children: (items: T[]) => ReactNode
}

export function ResourceView<T>({ resource, empty, children }: Props<T>) {
  if (resource.status === "loading") return <Loading />
  if (resource.status === "error") return <LoadError />
  if (resource.data.length === 0) return <p className="text-mist">{empty}</p>
  return children(resource.data)
}
