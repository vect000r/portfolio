import { useSite } from "@/components/layout/useSite"
import { LoadError, Loading } from "@/components/ui/Status"
import { containerClass } from "@/components/ui/styles"
import { cn } from "@/lib/utils"

export function HomePage() {
  const site = useSite()

  return (
    <div className={cn(containerClass, "py-20")}>
      {site.status === "loading" && <Loading />}
      {site.status === "error" && <LoadError />}
      {site.status === "ready" && (
        <>
          <h1>{site.data.site_title || "Portfolio"}</h1>
          <p className="mt-4 max-w-xl text-mist">{site.data.hero_headline || "This site is being rebuilt."}</p>
        </>
      )}
    </div>
  )
}
