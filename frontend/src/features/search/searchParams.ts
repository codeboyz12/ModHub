export type CourseSearchParams = {
  q?: string
  dept?: string[]
  day?: number[]
  time?: string[]
}

export const DAYS = [
  { value: 1, label: 'จันทร์' },
  { value: 2, label: 'อังคาร' },
  { value: 3, label: 'พุธ' },
  { value: 4, label: 'พฤหัสบดี' },
  { value: 5, label: 'ศุกร์' },
  { value: 6, label: 'เสาร์' },
  { value: 7, label: 'อาทิตย์' },
]

export const TIME_RANGES = [
  { value: '08:30-12:30', label: 'เช้า (08:30 - 12:30)' },
  { value: '12:30-16:30', label: 'บ่าย (12:30 - 16:30)' },
  // The contract needs an end time, so "16:30 onward" ends at 23:59.
  { value: '16:30-23:59', label: 'เย็น (16:30 เป็นต้นไป)' },
]

function text(value: unknown) {
  return value == null ? '' : String(value).trim()
}

/** The values of one filter: the URL holds one value or a list. No value means no filter. */
function list(value: unknown) {
  return [value].flat().map(text).filter(Boolean)
}

function orUndefined<T>(values: T[]) {
  return values.length > 0 ? values : undefined
}

/**
 * Reads the search from the page URL and drops every value the filters do not offer,
 * so an old or mistyped link still opens. `?q=335` arrives as a number and becomes text again.
 */
export function parseSearchParams(raw: Record<string, unknown>): CourseSearchParams {
  const days = list(raw.day)
  const times = list(raw.time)
  return {
    // Every key is set, even to undefined: the router merges this over the raw URL values.
    q: text(raw.q) || undefined,
    dept: orUndefined([...new Set(list(raw.dept))].sort()),
    day: orUndefined(DAYS.map(({ value }) => value).filter((day) => days.includes(String(day)))),
    time: orUndefined(TIME_RANGES.map(({ value }) => value).filter((time) => times.includes(time))),
  }
}
