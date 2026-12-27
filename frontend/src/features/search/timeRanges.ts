/** Time ranges are `HH:MM-HH:MM`, as in docs/api/openapi.yaml. HH:MM text sorts like the time. */

export const TIME_PRESETS = [
  { value: '08:30-12:30', label: 'เช้า (08:30 - 12:30)' },
  { value: '12:30-16:30', label: 'บ่าย (12:30 - 16:30)' },
  // The contract needs an end time, so "16:30 onward" ends at 23:59.
  { value: '16:30-23:59', label: 'เย็น (16:30 เป็นต้นไป)' },
]

const LAST_END = '23:59'
const RANGE = /^(?:[01]\d|2[0-3]):[0-5]\d-(?:[01]\d|2[0-3]):[0-5]\d$/

/** 00:00, 00:30, … 23:30 */
export const START_TIMES = Array.from({ length: 48 }, (_, index) => {
  const hour = String(Math.floor(index / 2)).padStart(2, '0')
  return `${hour}:${index % 2 === 0 ? '00' : '30'}`
})

export function endTimesAfter(start: string) {
  return [...START_TIMES, LAST_END].filter((time) => time > start)
}

export function splitRange(range: string) {
  const [start, end] = range.split('-')
  return { start, end }
}

export function isTimeRange(text: string) {
  const { start, end } = splitRange(text)
  return RANGE.test(text) && start < end
}

function isInside(inner: string, outer: string) {
  const a = splitRange(inner)
  const b = splitRange(outer)
  return a.start >= b.start && a.end <= b.end
}

/** Sorts the ranges and joins the ones that touch or overlap. */
export function joinRanges(ranges: string[]) {
  const joined: { start: string; end: string }[] = []
  for (const { start, end } of [...ranges].sort().map(splitRange)) {
    const last = joined.at(-1)
    if (last && start <= last.end) {
      last.end = end > last.end ? end : last.end
    } else {
      joined.push({ start, end })
    }
  }
  return joined.map(({ start, end }) => `${start}-${end}`)
}

/** The presets that lie completely inside one of the ranges. */
export function chosenPresets(ranges: string[]) {
  return TIME_PRESETS.map(({ value }) => value).filter((preset) =>
    ranges.some((range) => isInside(preset, range)),
  )
}

/** Adds the preset, or removes the range it is in. Other presets of that range stay. */
export function togglePreset(ranges: string[], preset: string) {
  const range = ranges.find((other) => isInside(preset, other))
  if (!range) {
    return joinRanges([...ranges, preset])
  }
  return joinRanges([
    ...ranges.filter((other) => other !== range),
    ...chosenPresets([range]).filter((other) => other !== preset),
  ])
}

/** Changes one end of a range. A start at or after the end moves the end to the next step. */
export function changeRange(ranges: string[], range: string, change: { start?: string; end?: string }) {
  const { start, end } = { ...splitRange(range), ...change }
  const changed = `${start}-${end > start ? end : endTimesAfter(start)[0]}`
  return joinRanges(ranges.map((other) => (other === range ? changed : other)))
}

export function rangeLabel(range: string) {
  const preset = TIME_PRESETS.find(({ value }) => value === range)
  const { start, end } = splitRange(range)
  return preset?.label ?? (end === LAST_END ? `${start} เป็นต้นไป` : `${start} - ${end}`)
}
