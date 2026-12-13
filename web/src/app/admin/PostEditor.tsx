import { useEffect, useId, useRef, useState, type FormEvent } from "react"
import { Link, useLocation, useNavigate, useParams } from "react-router"
import { ErrorText } from "@/components/admin/ErrorText"
import { ImageField } from "@/components/admin/ImageField"
import { PreviewPane } from "@/components/admin/PreviewPane"
import { headingClass, primaryButton, secondaryButton } from "@/components/admin/styles"
import { Loading } from "@/components/ui/Status"
import { inputClass } from "@/components/ui/styles"
import { adminApi, explain, type Post, type PostStatus, type PostWrite, type StoredImage } from "@/lib/admin"
import { ApiError } from "@/lib/api"
import { describePost, fromLocalInput, slugify, toLocalInput } from "@/lib/posts"

type Draft = {
  title: string
  slug: string
  summary: string
  body_md: string
  tags: string
  cover: StoredImage | null
  status: PostStatus
  publishAt: string
}

function toDraft(post: Post | null): Draft {
  return {
    title: post?.title ?? "",
    slug: post?.slug ?? "",
    summary: post?.summary ?? "",
    body_md: post?.body_md ?? "",
    tags: post?.tags.join(", ") ?? "",
    cover: post?.cover && post.cover_media_id ? { ...post.cover, id: post.cover_media_id } : null,
    status: post?.status ?? "draft",
    publishAt: toLocalInput(post?.publish_at ?? null),
  }
}

function splitTags(text: string) {
  return text
    .split(",")
    .map((tag) => tag.trim())
    .filter(Boolean)
}

function toBody(draft: Draft, saved: Post | null): PostWrite {
  const untouched = saved?.publish_at && draft.publishAt === toLocalInput(saved.publish_at)
  return {
    title: draft.title,
    slug: draft.slug,
    summary: draft.summary,
    body_md: draft.body_md,
    tags: splitTags(draft.tags),
    cover_media_id: draft.cover?.id ?? null,
    status: draft.status,
    publish_at: untouched ? saved.publish_at : fromLocalInput(draft.publishAt),
  }
}

export function PostRoute() {
  const { id } = useParams()
  const [post, setPost] = useState<Post | null>(null)
  const [problem, setProblem] = useState("")
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!id) return
    let current = true
    adminApi.post(id).then(
      (found) => {
        if (!current) return
        setPost(found)
        setProblem("")
      },
      (error: unknown) => {
        if (current) setProblem(explain(error))
      },
    )
    return () => {
      current = false
    }
  }, [id, attempt])

  if (!id) return <PostEditor key="new" post={null} />
  if (post && String(post.id) === id) return <PostEditor key={id} post={post} />
  if (!problem) return <Loading />
  return (
    <>
      <ErrorText message={problem} />
      <div className="mt-3 flex flex-wrap items-center gap-4">
        <button type="button" className={secondaryButton} onClick={() => setAttempt((count) => count + 1)}>
          Try again
        </button>
        <Link to="/admin/blog" className="underline">
          Back to posts
        </Link>
      </div>
    </>
  )
}

function PostEditor({ post }: { post: Post | null }) {
  const id = useId()
  const navigate = useNavigate()
  const arrived = useLocation().state as { notice?: string } | null
  const [saved, setSaved] = useState(post)
  const [draft, setDraft] = useState(() => toDraft(post))
  const [clean, setClean] = useState(() => JSON.stringify(toDraft(post)))
  const [slugTouched, setSlugTouched] = useState(Boolean(post))
  const [knownTags, setKnownTags] = useState<string[]>([])
  const [notice, setNotice] = useState(arrived?.notice ?? "")
  const [problem, setProblem] = useState("")
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)
  const [uploads, setUploads] = useState(0)
  const [leaving, setLeaving] = useState(false)
  const [now, setNow] = useState(() => Date.now())
  const cursor = useRef<number | null>(null)
  const dirty = JSON.stringify(draft) !== clean

  useEffect(() => {
    adminApi.blogTags().then(
      (found) => setKnownTags(found.map((tag) => tag.name)),
      () => setKnownTags([]),
    )
  }, [])

  useEffect(() => {
    if (!dirty) return
    const warn = (event: BeforeUnloadEvent) => event.preventDefault()
    const confirmLink = (event: MouseEvent) => {
      const link = (event.target as Element).closest("a[href]")
      if (!link || link.closest(".post-body")) return
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey) return
      if (!window.confirm("Leave without saving your changes?")) event.preventDefault()
    }
    window.addEventListener("beforeunload", warn)
    document.addEventListener("click", confirmLink, true)
    return () => {
      window.removeEventListener("beforeunload", warn)
      document.removeEventListener("click", confirmLink, true)
    }
  }, [dirty])

  function change(values: Partial<Draft>) {
    setNotice("")
    setDraft((current) => ({ ...current, ...values }))
  }

  function insertImage(image: StoredImage | null) {
    if (!image) return
    const alt = image.alt.replace(/[\\[\]]/g, "\\$&").replace(/\s+/g, " ")
    const at = cursor.current
    setNotice("Image added to the text.")
    setDraft((current) => {
      const index = at ?? current.body_md.length
      const before = current.body_md.slice(0, index)
      const after = current.body_md.slice(index)
      return { ...current, body_md: `${before}![${alt}](${image.url})${after}` }
    })
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    setNotice("")
    setProblem("")
    setErrors({})
    const sent = draft
    try {
      const write = toBody(sent, saved)
      const result = saved ? await adminApi.updatePost(saved.id, write) : await adminApi.createPost(write)
      const time = Date.now()
      const done = `Saved. ${describePost(result, time)}.`
      if (!saved) {
        navigate(`/admin/blog/${result.id}`, { replace: true, state: { notice: done } })
        return
      }
      const fresh = toDraft(result)
      setSaved(result)
      setClean(JSON.stringify(fresh))
      setDraft((current) => (current === sent ? fresh : current))
      setNow(time)
      setNotice(done)
    } catch (failure) {
      const found = failure instanceof ApiError ? failure.fields : {}
      setErrors(found)
      setProblem(Object.keys(found).length ? "Check the marked fields." : explain(failure))
    }
    setSaving(false)
  }

  const scheduled = draft.publishAt !== "" && new Date(draft.publishAt).getTime() > now
  const action =
    draft.status === "draft"
      ? "Save draft"
      : scheduled
        ? "Schedule post"
        : saved?.status === "published"
          ? "Update post"
          : "Publish post"
  const chosen = splitTags(draft.tags)
  const unused = knownTags.filter((tag) => !chosen.some((name) => name.toLowerCase() === tag.toLowerCase()))

  function field(name: string, hinted = false) {
    const inputId = `${id}-${name}`
    const notes = [hinted && `${inputId}-hint`, errors[name] && `${inputId}-error`].filter(Boolean)
    return {
      id: inputId,
      className: inputClass,
      "aria-invalid": Boolean(errors[name]),
      "aria-describedby": notes.join(" ") || undefined,
    }
  }

  function hint(name: string, text: string) {
    return (
      <p id={`${id}-${name}-hint`} className="mt-1 text-sm text-mist">
        {text}
      </p>
    )
  }

  function error(name: string) {
    return <ErrorText id={`${id}-${name}-error`} message={errors[name]} />
  }

  return (
    <>
      <h1 className={headingClass}>{saved ? `Edit ${saved.title}` : "Write a post"}</h1>
      <p className="mt-2 text-mist">
        {saved ? `Saved as: ${describePost(saved, now)}` : "Not saved yet"}
        {saved && dirty && " · You have unsaved changes"}
      </p>
      <form onSubmit={submit} className="mt-6 flex flex-col gap-6">
        <div className="flex max-w-xl flex-col gap-4">
          <div>
            <label htmlFor={`${id}-title`}>Title (required)</label>
            <input
              {...field("title")}
              required
              maxLength={160}
              value={draft.title}
              onChange={(event) =>
                change({
                  title: event.target.value,
                  ...(slugTouched ? {} : { slug: slugify(event.target.value) }),
                })
              }
            />
            {error("title")}
          </div>
          <div>
            <label htmlFor={`${id}-slug`}>Address name (required)</label>
            <input
              {...field("slug", true)}
              required
              maxLength={120}
              value={draft.slug}
              onChange={(event) => {
                setSlugTouched(true)
                change({ slug: event.target.value })
              }}
            />
            {hint("slug", "Lower-case letters, numbers and hyphens. Changing it breaks old links to this post.")}
            {error("slug")}
          </div>
          <div>
            <label htmlFor={`${id}-summary`}>Summary</label>
            <textarea
              {...field("summary")}
              rows={3}
              maxLength={500}
              value={draft.summary}
              onChange={(event) => change({ summary: event.target.value })}
            />
            {error("summary")}
          </div>
          <div>
            <label htmlFor={`${id}-tags`}>Tags</label>
            <input {...field("tags", true)} value={draft.tags} onChange={(event) => change({ tags: event.target.value })} />
            {hint("tags", "Separate with commas.")}
            {error("tags")}
            {unused.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {unused.map((tag) => (
                  <button
                    key={tag}
                    type="button"
                    className={secondaryButton}
                    onClick={() => change({ tags: [...chosen, tag].join(", ") })}
                  >
                    Add tag {tag}
                  </button>
                ))}
              </div>
            )}
          </div>
          <ImageField
            label="Cover image"
            value={draft.cover}
            error={errors.cover_media_id}
            onChange={(cover) => change({ cover })}
            onBusy={(busy) => setUploads((count) => count + (busy ? 1 : -1))}
          />
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <div className="min-w-0">
            <label htmlFor={`${id}-body_md`}>Text (Markdown)</label>
            <textarea
              {...field("body_md")}
              onBlur={(event) => (cursor.current = event.target.selectionStart)}
              rows={20}
              maxLength={100000}
              value={draft.body_md}
              onChange={(event) => change({ body_md: event.target.value })}
            />
            {error("body_md")}
          </div>
          <PreviewPane markdown={draft.body_md} />
        </div>

        <div className="flex max-w-xl flex-col gap-4">
          <ImageField
            label="Image inside the text"
            value={null}
            onChange={insertImage}
            onBusy={(busy) => setUploads((count) => count + (busy ? 1 : -1))}
          />
          <fieldset aria-describedby={errors.status ? `${id}-status-error` : undefined}>
            <legend className="font-bold">Visibility</legend>
            <label className="mr-6">
              <input type="radio" className="accent-orchid" checked={draft.status === "draft"} onChange={() => change({ status: "draft" })} /> Draft
              (only you can see it)
            </label>
            <label>
              <input
                type="radio"
                className="accent-orchid"
                checked={draft.status === "published"}
                onChange={() => change({ status: "published" })}
              />{" "}
              Published
            </label>
            {error("status")}
          </fieldset>
          <div>
            <label htmlFor={`${id}-publish_at`}>Publish date and time</label>
            <input
              {...field("publish_at", true)}
              type="datetime-local"
              value={draft.publishAt}
              onChange={(event) => change({ publishAt: event.target.value })}
            />
            {hint(
              "publish_at",
              `Your local time. A future date schedules the post. Empty means ${
                saved?.status === "published" ? "keep the current date" : "as soon as you publish"
              }.`,
            )}
            {error("publish_at")}
          </div>
          <ErrorText message={problem} />
          <p role="status">{notice}</p>
          <div className="flex flex-wrap items-center gap-3">
            <button type="submit" className={primaryButton} disabled={saving || uploads > 0}>
              {saving ? "Saving…" : action}
            </button>
            {leaving ? (
              <>
                <p>Leave without saving your changes?</p>
                <button type="button" className={secondaryButton} onClick={() => navigate("/admin/blog")}>
                  Yes, leave
                </button>
                <button type="button" className={secondaryButton} onClick={() => setLeaving(false)}>
                  Keep writing
                </button>
              </>
            ) : (
              <button
                type="button"
                className={secondaryButton}
                onClick={() => (dirty ? setLeaving(true) : navigate("/admin/blog"))}
              >
                Back to posts
              </button>
            )}
          </div>
        </div>
      </form>
    </>
  )
}
