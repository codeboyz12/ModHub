import { useState } from 'react'
import styles from './SearchFilters.module.css'
import { DAYS, type CourseSearchParams } from './searchParams.ts'
import {
  START_TIMES,
  TIME_PRESETS,
  changeRange,
  chosenPresets,
  endTimesAfter,
  rangeLabel,
  splitRange,
  togglePreset,
} from './timeRanges.ts'
import { useDepartments } from './useDepartments.ts'

type ChipGroupProps<T> = {
  legend: string
  options: { value: T; label: string }[]
  selected: T[] | undefined
  onToggle: (value: T) => void
  /** Puts every option on its own line. */
  stacked?: boolean
  /** Adds a chip that stands for "no filter". */
  onClear?: () => void
}

/** The values without this one. An empty filter is no filter. */
function without<T>(values: T[], value: T) {
  const rest = values.filter((other) => other !== value)
  return rest.length > 0 ? rest : undefined
}

function toggle<T>(values: T[] = [], value: T) {
  return values.includes(value) ? without(values, value) : [...values, value]
}

/** Any number of choices: a chip adds its value, a second click removes it. */
function ChipGroup<T extends string | number>({
  legend,
  options,
  selected = [],
  onToggle,
  stacked = false,
  onClear,
}: ChipGroupProps<T>) {
  const chip = (key: string, label: string, pressed: boolean, onClick: () => void) => (
    <button
      key={key}
      type="button"
      className={styles.chip}
      aria-pressed={pressed}
      onClick={onClick}
    >
      <span className={styles.pill}>{label}</span>
    </button>
  )

  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{legend}</legend>
      <div className={stacked ? styles.stack : styles.chips}>
        {onClear && chip('all', 'ทั้งหมด', selected.length === 0, onClear)}
        {options.map(({ value, label }) =>
          chip(String(value), label, selected.includes(value), () => onToggle(value)),
        )}
      </div>
    </fieldset>
  )
}

/** The times to choose from. A time from the URL that is not on a half hour is added. */
function timeOptions(times: string[], current: string) {
  return [...new Set([...times, current])].sort().map((time) => <option key={time}>{time}</option>)
}

type TimeRangesProps = {
  ranges: string[]
  onChange: (ranges: string[] | undefined) => void
}

/** One line for each chosen range, to change its start or end or remove it. */
function TimeRanges({ ranges, onChange }: TimeRangesProps) {
  return ranges.map((range, index) => {
    const { start, end } = splitRange(range)
    return (
      // The index keeps the focus in the list while its time changes.
      <div key={index} className={styles.range} role="group" aria-label={`ช่วงเวลาที่ ${index + 1}`}>
        <label>
          ตั้งแต่{' '}
          <select
            className={styles.time}
            value={start}
            onChange={(event) => onChange(changeRange(ranges, range, { start: event.target.value }))}
          >
            {timeOptions(START_TIMES, start)}
          </select>
        </label>
        <label>
          ถึง{' '}
          <select
            className={styles.time}
            value={end}
            onChange={(event) => onChange(changeRange(ranges, range, { end: event.target.value }))}
          >
            {timeOptions(endTimesAfter(start), end)}
          </select>
        </label>
        <button
          type="button"
          className={styles.remove}
          aria-label={`ลบช่วงเวลา ${rangeLabel(range)}`}
          onClick={() => onChange(without(ranges, range))}
        >
          <span aria-hidden="true">✕</span>
        </button>
      </div>
    )
  })
}

type SearchFiltersProps = {
  params: CourseSearchParams
  onSave: (params: CourseSearchParams) => void
  onBack: () => void
}

/** The filter screen. Choices apply on save; going back drops them. */
export function SearchFilters({ params, onSave, onBack }: SearchFiltersProps) {
  const [draft, setDraft] = useState(params)
  const departments = useDepartments()
  const times = draft.time ?? []
  const setTimes = (time: string[] | undefined) => setDraft({ ...draft, time })

  return (
    <main className={styles.screen}>
      <header className={styles.header}>
        <button type="button" className={styles.back} aria-label="กลับ" autoFocus onClick={onBack}>
          <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
            <path
              d="m15 5-7 7 7 7"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
        <h1 className={styles.title}>ตัวกรอง</h1>
        <button type="button" className={styles.link} onClick={() => setDraft({ q: params.q })}>
          ล้างทั้งหมด
        </button>
      </header>

      <ChipGroup
        legend="วันที่เรียน"
        options={DAYS}
        selected={draft.day}
        onToggle={(day) => setDraft({ ...draft, day: toggle(draft.day, day) })}
        onClear={() => setDraft({ ...draft, day: undefined })}
      />
      <ChipGroup
        legend="ภาควิชา"
        options={(departments.data ?? []).map((code) => ({ value: code, label: code }))}
        selected={draft.dept}
        onToggle={(dept) => setDraft({ ...draft, dept: toggle(draft.dept, dept) })}
        onClear={() => setDraft({ ...draft, dept: undefined })}
      />
      {departments.isError && (
        <p role="alert">
          โหลดภาควิชาไม่สำเร็จ{' '}
          <button type="button" className={styles.link} onClick={() => void departments.refetch()}>
            ลองใหม่
          </button>
        </p>
      )}
      <ChipGroup
        legend="เวลาเรียน"
        options={TIME_PRESETS}
        selected={chosenPresets(times)}
        onToggle={(preset) => setTimes(togglePreset(times, preset))}
        stacked
      />
      <TimeRanges ranges={times} onChange={setTimes} />

      <button type="button" className={styles.save} onClick={() => onSave(draft)}>
        บันทึก
      </button>
    </main>
  )
}

type SelectedFiltersProps = {
  params: CourseSearchParams
  onChange: (params: CourseSearchParams) => void
}

export function SelectedFilters({ params, onChange }: SelectedFiltersProps) {
  const { day = [], dept = [], time = [] } = params
  const selected = [
    ...DAYS.filter(({ value }) => day.includes(value)).map(({ value, label }) => ({
      key: `day:${value}`,
      label,
      rest: { ...params, day: without(day, value) },
    })),
    ...dept.map((code) => ({
      key: `dept:${code}`,
      label: code,
      rest: { ...params, dept: without(dept, code) },
    })),
    ...time.map((range) => ({
      key: `time:${range}`,
      label: rangeLabel(range),
      rest: { ...params, time: without(time, range) },
    })),
  ]

  if (selected.length === 0) {
    return null
  }

  return (
    <div className={styles.chips} role="group" aria-label="ตัวกรองที่เลือก">
      {selected.map(({ key, label, rest }) => (
        <button
          key={key}
          type="button"
          className={styles.tag}
          aria-label={`เอาตัวกรอง ${label} ออก`}
          onClick={() => onChange(rest)}
        >
          <span className={styles.pill}>
            {label} <span aria-hidden="true">✕</span>
          </span>
        </button>
      ))}
    </div>
  )
}
