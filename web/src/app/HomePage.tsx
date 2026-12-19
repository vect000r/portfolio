import { useEffect } from "react"
import { useLocation } from "react-router"
import { PageMeta } from "@/components/layout/PageMeta"
import { Section } from "@/components/layout/Section"
import { useSite } from "@/components/layout/useSite"
import { Hero } from "@/components/hero/Hero"
import { Contact } from "@/components/sections/Contact"
import { History } from "@/components/sections/History"
import { ProjectCards } from "@/components/sections/ProjectCards"
import { ResourceView } from "@/components/sections/ResourceView"
import { SkillWiring } from "@/components/sections/SkillWiring"
import { Writing } from "@/components/sections/Writing"
import { api } from "@/lib/api"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"

const POSTS_SHOWN = 3

function latestPosts(signal: AbortSignal) {
  return api.posts("", 1, signal).then((found) => found.items.slice(0, POSTS_SHOWN))
}

export function HomePage() {
  const site = useSite()
  useTitle(site.status === "ready" ? site.data.site_title || "Home" : "")
  const projects = useResource(api.projects)
  const skills = useResource(api.skills)
  const experience = useResource(api.experience)
  const education = useResource(api.education)
  const posts = useResource(latestPosts)
  const { hash } = useLocation()
  const settled = [site, projects, skills, experience, education, posts].every(
    (resource) => resource.status !== "loading",
  )

  useEffect(() => {
    if (settled && hash) document.getElementById(hash.slice(1))?.scrollIntoView()
  }, [settled, hash])

  return (
    <>
      {site.status === "ready" && (
        <PageMeta
          title={site.data.site_title || "Portfolio"}
          description={site.data.hero_headline || site.data.hero_lede}
          path="/"
          image={site.data.hero_photo?.url ?? "/og.png"}
        />
      )}
      <Hero site={site} />
      <Section id="projects" title="Projects">
        <ResourceView resource={projects} empty="No projects to show yet.">
          {(items) => <ProjectCards projects={items} />}
        </ResourceView>
      </Section>
      <Section id="skills" title="Skills" intro="Pick a skill to see which projects it went into.">
        <ResourceView resource={skills} empty="No skills listed yet.">
          {(items) => (
            <SkillWiring skills={items} projects={projects.status === "ready" ? projects.data : []} />
          )}
        </ResourceView>
      </Section>
      <History experience={experience} education={education} />
      <Writing posts={posts} />
      <Contact site={site.status === "ready" ? site.data : null} />
    </>
  )
}
