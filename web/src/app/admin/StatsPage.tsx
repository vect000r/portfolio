import { useEffect, useState, type FormEvent } from "react"
import { ErrorText } from "@/components/admin/ErrorText"
import { headingClass, secondaryButton } from "@/components/admin/styles"
import { ViewsChart } from "@/components/admin/ViewsChart"
import { Loading } from "@/components/ui/Status"
import { adminApi, explain, type Stats } from "@/lib/admin"

const inputClass = "mt-1 block rounded-lg border border-orchid bg-transparent px-3 py-1.5"

export function StatsPage() {
  const [range, setRange] = useState({ from: "", to: "" })
  const [asked, setAsked] = useState({ from: "", to: "" })
  const [stats, setStats] = useState<Stats | null>(null)
  const [problem, setProblem] = useState("")

  useEffect(() => {
    let current = true
    adminApi.stats(asked.from, asked.to).then(
      (found) => {
        if (!current) return
        setStats(found)
        setRange({ from: found.start, to: found.end })
        setProblem("")
      },
      (error: unknown) => {
        if (current) setProblem(explain(error))
      },
    )
    return () => {
      current = false
    }
  }, [asked])

  function show(event: FormEvent) {
    event.preventDefault()
    setProblem("")
    setAsked({ ...range })
  }

  return (
    <>
      <h1 className={headingClass}>Stats</h1>
      <form className="mt-6 flex flex-wrap items-end gap-4" onSubmit={show}>
        {(["from", "to"] as const).map((key) => (
          <label key={key}>
            {key === "from" ? "From" : "To"}
            <input
              type="date"
              className={inputClass}
              value={range[key]}
              onChange={(event) => setRange({ ...range, [key]: event.target.value })}
            />
          </label>
        ))}
        <button type="submit" className={secondaryButton}>
          Show
        </button>
      </form>
      <ErrorText message={problem} />
      {!stats && !problem && <Loading />}
      {stats && (
        <>
          <ViewsChart days={stats.days} />
          <div className="mt-8 grid gap-8 md:grid-cols-2">
            <Top title="Top pages" column="Page" rows={stats.paths.map((row) => [row.path, row.views])} />
            <Top title="Top referrers" column="Site" rows={stats.referrers.map((row) => [row.host, row.views])} />
          </div>
        </>
      )}
    </>
  )
}

function Top({ title, column, rows }: { title: string; column: string; rows: [string, number][] }) {
  return (
    <table className="w-full table-fixed self-start text-left">
      <caption className="mb-2 text-left font-bold">{title}</caption>
      <thead>
        <tr className="border-b border-border">
          <th scope="col">{column}</th>
          <th scope="col" className="w-20 text-right">
            Views
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map(([name, views]) => (
          <tr key={name} className="border-b border-border">
            <td className="py-1 break-all">{name}</td>
            <td className="text-right">{views}</td>
          </tr>
        ))}
        {rows.length === 0 && (
          <tr>
            <td colSpan={2} className="py-1">
              Nothing in this period.
            </td>
          </tr>
        )}
      </tbody>
    </table>
  )
}
