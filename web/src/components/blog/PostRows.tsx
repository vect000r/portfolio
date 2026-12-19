import { Link } from "react-router"
import { HyperText } from "@/components/magicui/hyper-text"
import type { PostSummary } from "@/lib/api"
import { published } from "@/lib/dates"

type Props = { posts: PostSummary[]; heading?: "h2" | "h3" }

export function PostRows({ posts, heading: Heading = "h2" }: Props) {
  return (
    <ul className="border-t border-border">
      {posts.map((post) => (
        <li key={post.slug} className="grid gap-2 border-b border-border py-7 md:grid-cols-[1fr_1fr_auto] md:gap-8">
          <Heading className="text-2xl font-bold [font-stretch:100%]">
            <Link to={`/blog/${post.slug}`} className="group/link">
              <HyperText>{post.title}</HyperText>
            </Link>
          </Heading>
          <p className="text-mist">{post.summary}</p>
          <p className="text-sm text-orchid md:text-right">
            <time dateTime={post.publish_at}>{published(post.publish_at)}</time>
            <span className="block">{post.reading_minutes} min read</span>
          </p>
        </li>
      ))}
    </ul>
  )
}
