import { useOutletContext } from "react-router"
import type { Site } from "@/lib/api"
import type { Resource } from "@/lib/useResource"

export function useSite() {
  return useOutletContext<Resource<Site>>()
}
