import { useCallback, useEffect, useState } from "react"
import { Link } from "react-router"
import { ErrorText } from "@/components/admin/ErrorText"
import { headingClass, primaryButton, secondaryButton } from "@/components/admin/styles"
import { Loading } from "@/components/ui/Status"
import { tagClass } from "@/components/ui/styles"
import { adminApi, explain, type PostListed } from "@/lib/admin"
import { describePost } from "@/lib/posts"

export function BlogPage() {
  const [posts, setPosts] = useState<PostListed[] | null>(null)
  const [problem, setProblem] = useState("")
  const [notice, setNotice] = useState("")
  const [deleting, setDeleting] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [now] = useState(() => Date.now())

  const load = useCallback(
    () =>
      adminApi.posts().then(
        (found) => {
          setPosts(found)
          setProblem("")
        },
        (error: unknown) => setProblem(explain(error)),
      ),
    [],
  )

  useEffect(() => {
    void load()
  }, [load])

  async function remove(post: PostListed) {
    setBusy(true)
    setNotice("")
    setProblem("")
    try {
      await adminApi.removePost(post.id)
      await load()
      setNotice(`Deleted “${post.title}”.`)
    } catch (failure) {
      setProblem(explain(failure))
    }
    setDeleting(null)
    setBusy(false)
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className={headingClass}>Blog</h1>
        <Link to="/admin/blog/new" className={primaryButton}>
          Write a post
        </Link>
      </div>
      {posts?.some((post) => post.is_demo) && (
        <p data-surface="grape" className="mt-4 rounded-lg bg-grape px-4 py-2">
          Some posts here are demo content. Edit one to keep it as your own.
        </p>
      )}
      <p role="status" className="mt-3">
        {notice}
      </p>
      <ErrorText message={problem} />
      {problem && (
        <button type="button" className={`mt-3 ${secondaryButton}`} onClick={() => void load()}>
          Reload the list
        </button>
      )}
      {!posts && !problem && <Loading />}
      {posts?.length === 0 && <p className="text-mist">No posts yet. Use “Write a post” to start the first one.</p>}
      {posts && posts.length > 0 && (
        <ul className="mt-3 divide-y divide-border border-y border-border">
          {posts.map((post) => (
            <li key={post.id} className="flex flex-wrap items-center gap-3 py-3">
              <div className="min-w-0 flex-1 basis-60 break-words">
                <span className="font-bold">{post.title}</span>
                {post.is_demo && <span className={`ml-2 ${tagClass}`}>Demo</span>}
                <p className="text-sm text-mist">{[describePost(post, now), ...post.tags].join(" · ")}</p>
              </div>
              {deleting === post.id ? (
                <div className="flex flex-wrap items-center gap-2">
                  <p>Delete “{post.title}”? This cannot be undone.</p>
                  <button type="button" className={secondaryButton} disabled={busy} onClick={() => void remove(post)}>
                    Yes, delete
                  </button>
                  <button type="button" className={secondaryButton} onClick={() => setDeleting(null)}>
                    Keep it
                  </button>
                </div>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <Link to={`/admin/blog/${post.id}`} className={secondaryButton} aria-label={`Edit ${post.title}`}>
                    Edit
                  </Link>
                  <button
                    type="button"
                    className={secondaryButton}
                    aria-label={`Delete ${post.title}`}
                    onClick={() => setDeleting(post.id)}
                  >
                    Delete
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
