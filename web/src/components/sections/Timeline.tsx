export type TimelineEntry = {
  dates: string
  title: string
  place: string
  note: string
  tags?: string[]
}

export function Timeline({ entries }: { entries: TimelineEntry[] }) {
  return (
    <ol className="border-l border-border">
      {entries.map((entry, index) => (
        <li key={index} className="relative pb-10 pl-6 last:pb-0">
          <span aria-hidden="true" className="absolute top-1 -left-[0.3rem] size-2.5 rounded-full bg-orchid" />
          <p className="text-orchid">{entry.dates}</p>
          <h3 className="mt-1">{entry.title}</h3>
          <p className="font-bold">{entry.place}</p>
          {entry.note && <p className="mt-2 max-w-md whitespace-pre-line text-mist">{entry.note}</p>}
          {entry.tags && entry.tags.length > 0 && (
            <p className="mt-2 text-sm text-mist">{entry.tags.join(", ")}</p>
          )}
        </li>
      ))}
    </ol>
  )
}
