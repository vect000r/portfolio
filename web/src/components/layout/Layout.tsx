import { useRef } from "react"
import { Outlet, useLocation } from "react-router"
import { SiteFooter } from "@/components/layout/SiteFooter"
import { SiteHeader } from "@/components/layout/SiteHeader"
import { useArrival } from "@/components/layout/useArrival"
import { api } from "@/lib/api"
import { useResource } from "@/lib/useResource"

export function Layout() {
  const site = useResource(api.site)
  const main = useRef<HTMLElement>(null)
  useArrival(main)
  const overHero = useLocation().pathname === "/"
  const title = site.status === "ready" ? site.data.site_title : ""

  return (
    <div className="flex min-h-svh flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:bg-paper focus:p-3 focus:text-background"
      >
        Skip to content
      </a>
      <SiteHeader title={title || "Home"} overlay={overHero} />
      <main ref={main} id="main" tabIndex={-1} className="flex-1 focus:outline-none">
        <Outlet context={site} />
      </main>
      <SiteFooter />
    </div>
  )
}
