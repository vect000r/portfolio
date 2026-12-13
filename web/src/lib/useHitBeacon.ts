import { useEffect, useRef } from "react"
import { useLocation } from "react-router"

export function useHitBeacon() {
  const { pathname } = useLocation()
  const last = useRef<string | null>(null)

  useEffect(() => {
    if (pathname === last.current) return
    const referrer = last.current === null ? document.referrer.slice(0, 400) : ""
    last.current = pathname
    if (/^\/admin(\/|$)/i.test(pathname)) return
    navigator.sendBeacon?.("/api/stats/hit", JSON.stringify({ path: pathname.slice(0, 400), referrer }))
  }, [pathname])
}
