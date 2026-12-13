type Day = { day: string; views: number }

const WIDTH = 600
const HEIGHT = 160

export function ViewsChart({ days }: { days: Day[] }) {
  const busiest = Math.max(0, ...days.map((entry) => entry.views))
  const points = (days.length === 1 ? [days[0], days[0]] : days)
    .map((entry, index, all) => {
      const x = (index / (all.length - 1)) * WIDTH
      const y = HEIGHT - (entry.views / Math.max(1, busiest)) * HEIGHT
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(" ")
  const total = days.reduce((sum, entry) => sum + entry.views, 0)

  return (
    <figure className="mt-6">
      <svg
        role="img"
        aria-label={`Views per day, ${total} in total, at most ${busiest} in one day`}
        viewBox={`0 -2 ${WIDTH} ${HEIGHT + 4}`}
        preserveAspectRatio="none"
        className="h-40 w-full border-b border-border"
      >
        <polyline points={points} fill="none" strokeWidth="2" vectorEffect="non-scaling-stroke" className="stroke-orchid" />
      </svg>
      <figcaption className="mt-2 flex justify-between gap-4 text-sm">
        <span>{days[0]?.day}</span>
        <span>
          {total} views, busiest day {busiest}
        </span>
        <span>{days.at(-1)?.day}</span>
      </figcaption>
    </figure>
  )
}
