import { useEffect, useRef, type RefObject } from "react"
import { useLocation, useNavigationType } from "react-router"

export function useArrival(main: RefObject<HTMLElement | null>) {
  const { pathname, hash } = useLocation()
  const action = useNavigationType()
  const previous = useRef(pathname)

  useEffect(() => {
    if (previous.current === pathname) return
    previous.current = pathname
    if (action === "POP") return
    if (!hash) window.scrollTo({ top: 0, behavior: "instant" })
    main.current?.focus({ preventScroll: true })
  }, [pathname, hash, action, main])
}
