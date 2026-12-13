import { useEffect, useState, type MouseEvent } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { adminApi, explain } from "@/lib/admin"

const DELAY_MS = 300

function stayOnPage(event: MouseEvent) {
  if ((event.target as Element).closest("a")) event.preventDefault()
}

export function PreviewPane({ markdown }: { markdown: string }) {
  const [html, setHtml] = useState("")
  const [problem, setProblem] = useState("")
  const empty = !markdown.trim()

  useEffect(() => {
    if (empty) return
    const controller = new AbortController()
    const timer = setTimeout(() => {
      adminApi.preview(markdown, controller.signal).then(
        (rendered) => {
          setHtml(rendered.body_html)
          setProblem("")
        },
        (error: unknown) => {
          if (!controller.signal.aborted) setProblem(explain(error))
        },
      )
    }, DELAY_MS)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [markdown, empty])

  return (
    <section aria-label="Preview" className="min-w-0 rounded-lg border border-border p-4">
      <h2 className="text-[1.25rem] [font-stretch:100%]">Preview</h2>
      <ErrorText message={empty ? "" : problem} />
      {empty ? (
        <p className="mt-3 text-mist">Start writing to see the post here.</p>
      ) : (
        <div className="post-body mt-3" onClick={stayOnPage} dangerouslySetInnerHTML={{ __html: html }} />
      )}
    </section>
  )
}
