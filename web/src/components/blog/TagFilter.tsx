import { Link } from "react-router"
import type { TagCount } from "@/lib/api"
import { cn } from "@/lib/utils"

const pill = "inline-block rounded-full px-3 py-1 text-sm"

export function TagFilter({ tags, chosen }: { tags: TagCount[]; chosen: string }) {
  const options = [{ slug: "", name: "All posts" }, ...tags]
  return (
    <nav aria-label="Topics">
      <ul className="flex flex-wrap gap-2">
        {options.map(({ slug, name }) => (
          <li key={slug}>
            <Link
              to={slug ? `/blog?tag=${encodeURIComponent(slug)}` : "/blog"}
              aria-current={slug === chosen ? "page" : undefined}
              className={cn(pill, slug === chosen ? "bg-paper text-background" : "bg-grape")}
            >
              {name}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  )
}
