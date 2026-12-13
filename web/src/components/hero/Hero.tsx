import { AsciiField } from "@/components/hero/AsciiField"
import { PressureName } from "@/components/hero/PressureName"
import { LoadError, Loading } from "@/components/ui/Status"
import { buttonClass, containerClass } from "@/components/ui/styles"
import type { Image, Site } from "@/lib/api"
import { portraitDensity } from "@/lib/field"
import type { Resource } from "@/lib/useResource"
import { cn } from "@/lib/utils"

function Portrait({ photo }: { photo: Image | null }) {
  return (
    <figure className="w-full max-w-64 justify-self-start lg:max-w-none">
      <div className="relative aspect-[4/5] touch-pan-y overflow-hidden rounded-t-full rounded-b-3xl border border-orchid bg-background">
        {photo ? (
          <img
            src={photo.url}
            alt={photo.alt}
            width={photo.width}
            height={photo.height}
            className="absolute inset-0 h-full w-full object-cover"
          />
        ) : (
          <AsciiField cell={11} density={portraitDensity} className="absolute inset-0 h-full w-full" />
        )}
      </div>
      {!photo && <figcaption className="mt-3 text-mist">Photo placeholder</figcaption>}
    </figure>
  )
}

function Introduction({ site }: { site: Site }) {
  return (
    <div className="pointer-events-none [text-shadow:0_0_18px_var(--color-background),0_0_6px_var(--color-background)]">
      {site.site_title ? (
        <PressureName
          text={site.site_title}
          className="text-[clamp(min(4.5rem,15vw),13vw,9.5rem)] leading-[0.92] font-[450]"
        />
      ) : (
        <h1>Nothing here yet</h1>
      )}
      {site.hero_kicker && <p className="mt-6 text-orchid">{site.hero_kicker}</p>}
      {site.hero_headline && (
        <p className="mt-4 max-w-xl text-2xl leading-snug font-bold sm:text-3xl">{site.hero_headline}</p>
      )}
      {site.hero_lede && <p className="mt-4 max-w-md text-mist">{site.hero_lede}</p>}
      <div className="pointer-events-auto mt-8 flex flex-wrap gap-3 [text-shadow:none]">
        <a href="#projects" className={buttonClass("primary")}>
          See the projects
        </a>
        <a href="#contact" className={buttonClass("secondary")}>
          Get in touch
        </a>
      </div>
    </div>
  )
}

export function Hero({ site }: { site: Resource<Site> }) {
  return (
    <div className="relative isolate flex min-h-svh items-center overflow-hidden">
      <AsciiField className="absolute inset-0 -z-10 h-full w-full" />
      <div className={cn(containerClass, "grid items-center gap-10 pt-32 pb-16 lg:grid-cols-[1fr_20rem]")}>
        {site.status === "loading" && <Loading />}
        {site.status === "error" && <LoadError />}
        {site.status === "ready" && (
          <>
            <Introduction site={site.data} />
            <Portrait photo={site.data.hero_photo} />
          </>
        )}
      </div>
    </div>
  )
}
