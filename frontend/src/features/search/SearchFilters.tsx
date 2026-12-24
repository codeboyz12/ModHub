import { useState } from 'react'
import styles from './SearchFilters.module.css'
import { DAYS, TIME_RANGES, type CourseSearchParams } from './searchParams.ts'
import { useDepartments } from './useDepartments.ts'

type ChipGroupProps<T> = {
  legend: string
  options: { value: T; label: string }[]
  selected: T[] | undefined
  onSelect: (values: T[] | undefined) => void
  /** Puts every option on its own line. */
  stacked?: boolean
  /** Adds a chip that stands for "no filter". */
  withAll?: boolean
}

/** The values without this one. An empty filter is no filter. */
function without<T>(values: T[], value: T) {
  const rest = values.filter((other) => other !== value)
  return rest.length > 0 ? rest : undefined
}

/** Any number of choices: a chip adds its value, a second click removes it. */
function ChipGroup<T extends string | number>({
  legend,
  options,
  selected = [],
  onSelect,
  stacked = false,
  withAll = false,
}: ChipGroupProps<T>) {
  const chip = (key: string, label: string, pressed: boolean, next: T[] | undefined) => (
    <button
      key={key}
      type="button"
      className={styles.chip}
      aria-pressed={pressed}
      onClick={() => onSelect(next)}
    >
      <span className={styles.pill}>{label}</span>
    </button>
  )

  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{legend}</legend>
      <div className={stacked ? styles.stack : styles.chips}>
        {withAll && chip('all', 'ทั้งหมด', selected.length === 0, undefined)}
        {options.map(({ value, label }) => {
          const pressed = selected.includes(value)
          const next = pressed ? without(selected, value) : [...selected, value]
          return chip(String(value), label, pressed, next)
        })}
      </div>
    </fieldset>
  )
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
        onSelect={(day) => setDraft({ ...draft, day })}
        withAll
      />
      <ChipGroup
        legend="ภาควิชา"
        options={(departments.data ?? []).map((code) => ({ value: code, label: code }))}
        selected={draft.dept}
        onSelect={(dept) => setDraft({ ...draft, dept })}
        withAll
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
        options={TIME_RANGES}
        selected={draft.time}
        onSelect={(time) => setDraft({ ...draft, time })}
        stacked
      />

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
      label,
      rest: { ...params, day: without(day, value) },
    })),
    ...dept.map((code) => ({ label: code, rest: { ...params, dept: without(dept, code) } })),
    ...TIME_RANGES.filter(({ value }) => time.includes(value)).map(({ value, label }) => ({
      label,
      rest: { ...params, time: without(time, value) },
    })),
  ]

  if (selected.length === 0) {
    return null
  }

  return (
    <div className={styles.chips} role="group" aria-label="ตัวกรองที่เลือก">
      {selected.map(({ label, rest }) => (
        <button
          key={label}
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
