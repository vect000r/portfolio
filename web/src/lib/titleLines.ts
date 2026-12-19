export const TITLE_LINE = 13

export function titleLines(text: string) {
  return text
    .trim()
    .split(/\s+/)
    .reduce<string[]>((lines, word) => {
      const last = lines[lines.length - 1]
      if (last !== undefined && last.length + word.length < TITLE_LINE) {
        return [...lines.slice(0, -1), `${last} ${word}`]
      }
      return [...lines, word]
    }, [])
}
