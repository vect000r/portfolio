import { containerClass } from "@/components/ui/styles"
import type { Site } from "@/lib/api"
import { cn } from "@/lib/utils"

const address = "mt-6 font-display text-[clamp(1.5rem,5vw,3rem)] leading-tight font-bold break-words"

export function Contact({ site }: { site: Site | null }) {
  const links = [
    { label: "GitHub", url: site?.github_url },
    { label: "LinkedIn", url: site?.linkedin_url },
  ].filter((link) => link.url)

  return (
    <section id="contact" aria-labelledby="contact-title" className={cn(containerClass, "py-20 sm:py-28")}>
      <div data-surface="grape" className="rounded-3xl bg-grape px-6 py-14 sm:px-12">
        <h2 id="contact-title">Say hello</h2>
        {site && (
          <p className={address}>
            {site.contact_email ? (
              <a href={`mailto:${site.contact_email}`} className="hover:underline">
                {site.contact_email}
              </a>
            ) : (
              "Email coming soon"
            )}
          </p>
        )}
        {links.length > 0 && (
          <ul className="mt-6 flex flex-wrap gap-6">
            {links.map(({ label, url }) => (
              <li key={label}>
                <a href={url!} rel="noopener noreferrer" className="underline">
                  {label}
                </a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
