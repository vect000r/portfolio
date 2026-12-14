import { useCallback } from "react"
import { Link, useParams } from "react-router"
import { NotFoundPage } from "@/app/NotFoundPage"
import { PostRows } from "@/components/blog/PostRows"
import { PageHero } from "@/components/layout/PageHero"
import { PageMeta } from "@/components/layout/PageMeta"
import { Section } from "@/components/layout/Section"
import { LoadError, Loading } from "@/components/ui/Status"
import { containerClass, tagClass } from "@/components/ui/styles"
import { api, ApiError, type Post } from "@/lib/api"
import { published } from "@/lib/dates"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"
import { cn } from "@/lib/utils"

const back = { to: "/blog", label: "All posts" }
const MORE_SHOWN = 3

function latest(signal: AbortSignal) {
  return api.posts("", 1, signal)
}

function MorePosts({ current }: { current: string }) {
  const posts = useResource(latest)
  if (posts.status !== "ready") return null
  const others = posts.data.items.filter((post) => post.slug !== current).slice(0, MORE_SHOWN)
  if (others.length === 0) return null

  return (
    <Section title="More writing">
      <PostRows posts={others} heading="h3" />
    </Section>
  )
}

function Article({ post }: { post: Post }) {
  useTitle(post.title)

  return (
    <>
      <article>
        <PageMeta
          title={post.title}
          description={post.summary}
          path={`/blog/${post.slug}`}
          type="article"
          image={post.cover?.url ?? "/og.png"}
        />
        <PageHero title={post.title} back={back}>
          <p className="mt-8 text-orchid">
            <time dateTime={post.publish_at}>{published(post.publish_at)}</time>, {post.reading_minutes} min read
          </p>
          {post.tags.length > 0 && (
            <ul aria-label="Topics" className="mt-4 flex flex-wrap gap-2 [text-shadow:none]">
              {post.tags.map((tag) => (
                <li key={tag.slug}>
                  <Link to={`/blog?tag=${encodeURIComponent(tag.slug)}`} className={cn(tagClass, "inline-block")}>
                    {tag.name}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </PageHero>
        <div className={cn(containerClass, "py-20 sm:py-28")}>
          {post.cover && (
            <img
              src={post.cover.url}
              alt={post.cover.alt}
              width={post.cover.width}
              height={post.cover.height}
              className="mb-12 h-auto w-full max-w-4xl rounded-3xl border border-border"
            />
          )}
          <div className="post-body" dangerouslySetInnerHTML={{ __html: post.body_html }} />
        </div>
      </article>
      <MorePosts current={post.slug} />
    </>
  )
}

export function PostPage() {
  const { slug = "" } = useParams()
  const load = useCallback((signal: AbortSignal) => api.post(slug, signal), [slug])
  const post = useResource(load)

  if (post.status === "error" && post.error instanceof ApiError && post.error.status === 404) {
    return <NotFoundPage />
  }
  if (post.status === "ready") return <Article post={post.data} />

  return <PageHero back={back}>{post.status === "loading" ? <Loading /> : <LoadError />}</PageHero>
}
