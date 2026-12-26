import { isTimeRange, joinRanges } from './timeRanges.ts'

// The limits of `q` and of one `dept` in docs/api/openapi.yaml. A longer value answers 400.
export const MAX_KEYWORD_LENGTH = 300
const MAX_DEPT_LENGTH = 32

export type CourseSearchParams = {
  q?: string
  dept?: string[]
  day?: number[]
  time?: string[]
}

/** The page URL: the search, and whether the filter screen is open. */
export type SearchPageParams = CourseSearchParams & { filters?: 1 }

export const DAYS = [
  { value: 1, label: 'จันทร์' },
  { value: 2, label: 'อังคาร' },
  { value: 3, label: 'พุธ' },
  { value: 4, label: 'พฤหัสบดี' },
  { value: 5, label: 'ศุกร์' },
  { value: 6, label: 'เสาร์' },
  { value: 7, label: 'อาทิตย์' },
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
 * Reads the search from the page URL and drops every value the filters cannot show,
 * so an old or mistyped link still opens. `?q=335` arrives as a number and becomes text again.
 */
export function parseSearchParams(raw: Record<string, unknown>): SearchPageParams {
  const days = list(raw.day)
  const depts = list(raw.dept).filter((code) => code.length <= MAX_DEPT_LENGTH)
  return {
    // Every key is set, even to undefined: the router merges this over the raw URL values.
    q: text(raw.q).slice(0, MAX_KEYWORD_LENGTH).trim() || undefined,
    dept: orUndefined([...new Set(depts)].sort()),
    day: orUndefined(DAYS.map(({ value }) => value).filter((day) => days.includes(String(day)))),
    time: orUndefined(joinRanges(list(raw.time).filter(isTimeRange))),
    filters: text(raw.filters) === '1' ? 1 : undefined,
  }
}
