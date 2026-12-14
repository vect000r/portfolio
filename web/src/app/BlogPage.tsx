import { useCallback } from "react"
import { Link, useSearchParams } from "react-router"
import { PostRows } from "@/components/blog/PostRows"
import { TagFilter } from "@/components/blog/TagFilter"
import { PageHero } from "@/components/layout/PageHero"
import { PageMeta } from "@/components/layout/PageMeta"
import { useSite } from "@/components/layout/useSite"
import { LoadError, Loading } from "@/components/ui/Status"
import { buttonClass, containerClass } from "@/components/ui/styles"
import { api, type PostPage } from "@/lib/api"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"
import { cn } from "@/lib/utils"

function pageLink(tag: string, page: number) {
  const query = new URLSearchParams()
  if (tag) query.set("tag", tag)
  if (page > 1) query.set("page", String(page))
  return query.size ? `/blog?${query}` : "/blog"
}

function Posts({ found, tag }: { found: PostPage; tag: string }) {
  if (found.total === 0) {
    return <p className="text-mist">{tag ? "No posts on this topic yet." : "No posts yet."}</p>
  }
  return (
    <>
      {found.items.length > 0 ? (
        <PostRows posts={found.items} />
      ) : (
        <p className="text-mist">There are no posts on this page.</p>
      )}
      <div className="mt-8 flex flex-wrap gap-3">
        {found.page > 1 && (
          <Link to={pageLink(tag, Math.min(found.page - 1, found.pages))} className={buttonClass("secondary")}>
            Newer posts
          </Link>
        )}
        {found.page < found.pages && (
          <Link to={pageLink(tag, found.page + 1)} className={buttonClass("secondary")}>
            Older posts
          </Link>
        )}
      </div>
    </>
  )
}

export function BlogPage() {
  const [search] = useSearchParams()
  const tag = search.get("tag") ?? ""
  const asked = Number(search.get("page") ?? 1)
  const page = Number.isInteger(asked) && asked > 0 ? asked : 1
  const load = useCallback((signal: AbortSignal) => api.posts(tag, page, signal), [tag, page])
  const posts = useResource(load)
  const tags = useResource(api.tags)
  const site = useSite()
  const owner = site.status === "ready" ? site.data.site_title : ""
  const title = owner ? `Writing, ${owner}` : "Writing"
  useTitle(title)

  return (
    <>
      <PageMeta
        title={title}
        description={site.status === "ready" ? site.data.hero_lede : ""}
        path="/blog"
        image="/og.png"
      />
      <PageHero title="Writing">
        <p className="mt-6">
          <a href="/blog/rss.xml" className="text-orchid underline">
            RSS feed
          </a>
        </p>
        {tags.status === "ready" && tags.data.length > 0 && (
          <div className="mt-8 [text-shadow:none]">
            <TagFilter tags={tags.data} chosen={tag} />
          </div>
        )}
      </PageHero>
      <div className={cn(containerClass, "py-12 sm:py-16")}>
        {posts.status === "loading" && <Loading />}
        {posts.status === "error" && <LoadError />}
        {posts.status === "ready" && <Posts found={posts.data} tag={tag} />}
      </div>
    </>
  )
}
