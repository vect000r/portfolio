import { useCallback, useEffect, useState } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { RecordForm } from "@/components/admin/RecordForm"
import type { Resource } from "@/components/admin/resources"
import { headingClass, primaryButton, secondaryButton } from "@/components/admin/styles"
import { Loading } from "@/components/ui/Status"
import { tagClass } from "@/components/ui/styles"
import { adminApi, explain, type Row, type Values } from "@/lib/admin"

export function ResourcePage({ resource }: { resource: Resource }) {
  const { path, singular } = resource
  const [rows, setRows] = useState<Row[] | null>(null)
  const [problem, setProblem] = useState("")
  const [notice, setNotice] = useState("")
  const [editing, setEditing] = useState<Row | "new" | null>(null)
  const [deleting, setDeleting] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(
    () =>
      adminApi.list(path).then(
        (found) => {
          setRows(found)
          setProblem("")
        },
        (error: unknown) => setProblem(explain(error)),
      ),
    [path],
  )

  useEffect(() => {
    void load()
  }, [load])

  async function save(body: Values) {
    const saved =
      editing === "new" || editing === null
        ? await adminApi.create(path, body)
        : await adminApi.update(path, editing.id, body)
    setEditing(null)
    setNotice(`Saved “${resource.name(saved)}”.`)
    await load()
  }

  async function act(change: () => Promise<void>, done: string) {
    setBusy(true)
    setNotice("")
    setProblem("")
    try {
      await change()
      await load()
      setNotice(done)
    } catch (failure) {
      setProblem(explain(failure))
    }
    setDeleting(null)
    setBusy(false)
  }

  function move(index: number, step: -1 | 1) {
    const ids = rows!.map((row) => row.id)
    const [moved] = ids.splice(index, 1)
    ids.splice(index + step, 0, moved)
    void act(() => adminApi.reorder(path, ids), "Order saved.")
  }

  function open(target: Row | "new") {
    setNotice("")
    setDeleting(null)
    setEditing(target)
  }

  if (editing) {
    return (
      <>
        <h1 className={headingClass}>{editing === "new" ? `Add ${singular}` : `Edit ${resource.name(editing)}`}</h1>
        <div className="mt-6">
          <RecordForm
            fields={resource.fields}
            initial={editing === "new" ? {} : editing}
            submitLabel={`Save ${singular}`}
            onSubmit={save}
            onCancel={() => setEditing(null)}
          />
        </div>
      </>
    )
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className={headingClass}>{resource.title}</h1>
        <button type="button" className={primaryButton} onClick={() => open("new")}>
          Add {singular}
        </button>
      </div>
      {rows?.some((row) => row.is_demo) && (
        <p data-surface="grape" className="mt-4 rounded-lg bg-grape px-4 py-2">
          Some items here are demo content. Edit one to keep it as your own.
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
      {!rows && !problem && <Loading />}
      {rows?.length === 0 && <p className="text-mist">Nothing here yet. Use “Add {singular}” to create the first one.</p>}
      {rows && rows.length > 0 && (
        <ul className="mt-3 divide-y divide-border border-y border-border">
          {rows.map((row, index) => {
            const name = resource.name(row)
            return (
              <li key={row.id} className="flex flex-wrap items-center gap-3 py-3">
                <div className="min-w-0 flex-1 basis-60 break-words">
                  <span className="font-bold">{name}</span>
                  {row.is_demo && <span className={`ml-2 ${tagClass}`}>Demo</span>}
                  <p className="text-sm text-mist">{resource.detail(row)}</p>
                </div>
                {deleting === row.id ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <p>Delete “{name}”? This cannot be undone.</p>
                    <button
                      type="button"
                      className={secondaryButton}
                      disabled={busy}
                      onClick={() => void act(() => adminApi.remove(path, row.id), `Deleted “${name}”.`)}
                    >
                      Yes, delete
                    </button>
                    <button type="button" className={secondaryButton} onClick={() => setDeleting(null)}>
                      Keep it
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className={secondaryButton}
                      aria-label={`Move ${name} up`}
                      disabled={busy || index === 0}
                      onClick={() => move(index, -1)}
                    >
                      Up
                    </button>
                    <button
                      type="button"
                      className={secondaryButton}
                      aria-label={`Move ${name} down`}
                      disabled={busy || index === rows.length - 1}
                      onClick={() => move(index, 1)}
                    >
                      Down
                    </button>
                    <button type="button" className={secondaryButton} aria-label={`Edit ${name}`} onClick={() => open(row)}>
                      Edit
                    </button>
                    <button
                      type="button"
                      className={secondaryButton}
                      aria-label={`Delete ${name}`}
                      onClick={() => setDeleting(row.id)}
                    >
                      Delete
                    </button>
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}
