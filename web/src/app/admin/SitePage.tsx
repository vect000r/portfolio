import { useCallback, useEffect, useState } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { RecordForm } from "@/components/admin/RecordForm"
import { siteFields } from "@/components/admin/resources"
import { headingClass, secondaryButton } from "@/components/admin/styles"
import { Loading } from "@/components/ui/Status"
import { adminApi, explain, type Values } from "@/lib/admin"

export function SitePage() {
  const [site, setSite] = useState<Values | null>(null)
  const [problem, setProblem] = useState("")
  const [notice, setNotice] = useState("")

  const load = useCallback(
    () =>
      adminApi.site().then(
        (found) => {
          setSite(found)
          setProblem("")
        },
        (error: unknown) => setProblem(explain(error)),
      ),
    [],
  )

  useEffect(() => {
    void load()
  }, [load])

  async function save(body: Values) {
    setNotice("")
    await adminApi.saveSite(body)
    setNotice("Saved.")
  }

  return (
    <>
      <h1 className={headingClass}>Site</h1>
      <div className="mt-6">
        <ErrorText message={problem} />
        {problem && (
          <button type="button" className={`mt-3 ${secondaryButton}`} onClick={() => void load()}>
            Try again
          </button>
        )}
        {!site && !problem && <Loading />}
        {site && <RecordForm fields={siteFields} initial={site} submitLabel="Save site" onSubmit={save} />}
        <p role="status" className="mt-3">
          {notice}
        </p>
      </div>
    </>
  )
}
