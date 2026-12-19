const month = new Intl.DateTimeFormat("en-GB", { month: "short", year: "numeric", timeZone: "UTC" })

function format(date: string) {
  return month.format(new Date(`${date}T00:00:00Z`))
}

export function period(start: string, end: string | null) {
  return `${format(start)} to ${end ? format(end) : "now"}`
}

const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" })

export function published(moment: string) {
  return day.format(new Date(moment))
}
