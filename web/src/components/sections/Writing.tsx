import { Link } from "react-router"
import { PostRows } from "@/components/blog/PostRows"
import { Section } from "@/components/layout/Section"
import { ResourceView } from "@/components/sections/ResourceView"
import type { PostSummary } from "@/lib/api"
import type { Resource } from "@/lib/useResource"

export function Writing({ posts }: { posts: Resource<PostSummary[]> }) {
  return (
    <Section id="writing" title="Writing">
      <ResourceView resource={posts} empty="No posts yet.">
        {(items) => (
          <>
            <PostRows posts={items} heading="h3" />
            <p className="mt-6">
              <Link to="/blog" className="text-orchid underline">
                All posts
              </Link>
            </p>
          </>
        )}
      </ResourceView>
    </Section>
  )
}
