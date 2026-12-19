import { useEffect, useState } from "react"
import { adminApi, CHANGED } from "@/lib/admin"

export function DemoBanner() {
  const [live, setLive] = useState(false)

  useEffect(() => {
    let mounted = true
    const check = () =>
      void adminApi.demo().then(
        (status) => mounted && setLive(status.demo),
        () => {},
      )
    check()
    window.addEventListener(CHANGED, check)
    return () => {
      mounted = false
      window.removeEventListener(CHANGED, check)
    }
  }, [])

  if (!live) return null
  return (
    <p data-surface="grape" className="mt-4 rounded-lg bg-grape px-4 py-2 font-bold">
      Demo content is live
    </p>
  )
}
