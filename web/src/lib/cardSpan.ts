export function cardSpan(index: number, count: number): 1 | 2 | 3 {
  const place = index % 4
  if (index === count - 1 && (place === 0 || place === 2)) return 3
  return place === 0 || place === 3 ? 2 : 1
}
