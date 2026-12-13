import { useCallback } from "react"
import { Link, useParams } from "react-router"
import { NotFoundPage } from "@/app/NotFoundPage"
import { PageMeta } from "@/components/layout/PageMeta"
import { LoadError, Loading } from "@/components/ui/Status"
import { containerClass, tagClass } from "@/components/ui/styles"
import { api, ApiError, type Post } from "@/lib/api"
import { published } from "@/lib/dates"
import { useResource } from "@/lib/useResource"
import { useTitle } from "@/lib/useTitle"
import { cn } from "@/lib/utils"

function Article({ post }: { post: Post }) {
  useTitle(post.title)

  return (
    <article>
      <PageMeta
        title={post.title}
        description={post.summary}
        path={`/blog/${post.slug}`}
        type="article"
        image={post.cover?.url ?? "/og.png"}
      />
      <h1>{post.title}</h1>
      <p className="mt-4 text-orchid">
        <time dateTime={post.publish_at}>{published(post.publish_at)}</time>, {post.reading_minutes} min read
      </p>
      {post.tags.length > 0 && (
        <ul aria-label="Topics" className="mt-4 flex flex-wrap gap-2">
          {post.tags.map((tag) => (
            <li key={tag.slug}>
              <Link to={`/blog?tag=${encodeURIComponent(tag.slug)}`} className={cn(tagClass, "inline-block")}>
                {tag.name}
              </Link>
            </li>
          ))}
        </ul>
      )}
      {post.cover && (
        <img
          src={post.cover.url}
          alt={post.cover.alt}
          width={post.cover.width}
          height={post.cover.height}
          className="mt-8 h-auto w-full rounded-2xl"
        />
      )}
      <div className="post-body mt-10" dangerouslySetInnerHTML={{ __html: post.body_html }} />
    </article>
  )
}

export function PostPage() {
  const { slug = "" } = useParams()
  const load = useCallback((signal: AbortSignal) => api.post(slug, signal), [slug])
  const post = useResource(load)

  if (post.status === "error" && post.error instanceof ApiError && post.error.status === 404) {
    return <NotFoundPage />
  }

  return (
    <div className={cn(containerClass, "py-20")}>
      <div className="max-w-[40rem]">
        <p className="mb-8">
          <Link to="/blog" className="text-orchid underline">
            All posts
          </Link>
        </p>
        {post.status === "loading" && <Loading />}
        {post.status === "error" && <LoadError />}
        {post.status === "ready" && <Article post={post.data} />}
      </div>
    </div>
  )
}
