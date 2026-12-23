export type CourseSearchParams = {
  q?: string
  dept?: string
  day?: number
  time?: string
}

export const DAYS = [
  { value: 1, label: 'Mon' },
  { value: 2, label: 'Tue' },
  { value: 3, label: 'Wed' },
  { value: 4, label: 'Thu' },
  { value: 5, label: 'Fri' },
  { value: 6, label: 'Sat' },
  { value: 7, label: 'Sun' },
]

export const TIME_RANGES = [
  { value: '08:30-12:30', label: 'Morning (08:30 - 12:30)' },
  { value: '12:30-16:30', label: 'Afternoon (12:30 - 16:30)' },
  // The contract needs an end time, so "16:30 onward" ends at 23:59.
  { value: '16:30-23:59', label: 'Evening class (16:30 onward)' },
]

function text(value: unknown) {
  return value == null ? '' : String(value).trim()
}

/**
 * Reads the search from the page URL and drops every value the filters do not offer,
 * so an old or mistyped link still opens. `?q=335` arrives as a number and becomes text again.
 */
export function parseSearchParams(raw: Record<string, unknown>): CourseSearchParams {
  return {
    // Every key is set, even to undefined: the router merges this over the raw URL values.
    q: text(raw.q) || undefined,
    dept: text(raw.dept) || undefined,
    day: DAYS.find((option) => option.value === Number(raw.day))?.value,
    time: TIME_RANGES.find((option) => option.value === raw.time)?.value,
  }
}
