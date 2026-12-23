import styles from './SearchFilters.module.css'
import { DAYS, TIME_RANGES, type CourseSearchParams } from './searchParams.ts'
import { useDepartments } from './useDepartments.ts'

type FiltersProps = {
  params: CourseSearchParams
  onChange: (params: CourseSearchParams) => void
}

type ChipGroupProps<T> = {
  legend: string
  options: { value: T; label: string }[]
  selected: T | undefined
  onSelect: (value: T | undefined) => void
}

/** One choice at most: another chip replaces it, the same chip removes it. */
function ChipGroup<T extends string | number>({
  legend,
  options,
  selected,
  onSelect,
}: ChipGroupProps<T>) {
  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{legend}</legend>
      <div className={styles.chips}>
        {options.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            className={styles.chip}
            aria-pressed={value === selected}
            onClick={() => onSelect(value === selected ? undefined : value)}
          >
            {label}
          </button>
        ))}
      </div>
    </fieldset>
  )
}

export function SearchFilters({ params, onChange }: FiltersProps) {
  const departments = useDepartments()

  return (
    <div className={styles.panel}>
      <ChipGroup
        legend="ภาควิชา"
        options={(departments.data ?? []).map((code) => ({ value: code, label: code }))}
        selected={params.dept}
        onSelect={(dept) => onChange({ ...params, dept })}
      />
      {departments.isPending && <p>กำลังโหลดภาควิชา</p>}
      {departments.isError && (
        <p role="alert">
          โหลดภาควิชาไม่สำเร็จ{' '}
          <button type="button" className={styles.link} onClick={() => void departments.refetch()}>
            ลองใหม่
          </button>
        </p>
      )}
      <ChipGroup
        legend="วันที่เรียน"
        options={DAYS}
        selected={params.day}
        onSelect={(day) => onChange({ ...params, day })}
      />
      <ChipGroup
        legend="เวลาเรียน"
        options={TIME_RANGES}
        selected={params.time}
        onSelect={(time) => onChange({ ...params, time })}
      />
    </div>
  )
}

export function SelectedFilters({ params, onChange }: FiltersProps) {
  const selected = [
    { key: 'dept', label: params.dept },
    { key: 'day', label: DAYS.find(({ value }) => value === params.day)?.label },
    { key: 'time', label: TIME_RANGES.find(({ value }) => value === params.time)?.label },
  ].filter(({ label }) => label)

  if (selected.length === 0) {
    return null
  }

  return (
    <div className={styles.selected} role="group" aria-label="ตัวกรองที่เลือก">
      {selected.map(({ key, label }) => (
        <button
          key={key}
          type="button"
          className={styles.tag}
          aria-label={`เอาตัวกรอง ${label} ออก`}
          onClick={() => onChange({ ...params, [key]: undefined })}
        >
          {label} <span aria-hidden="true">✕</span>
        </button>
      ))}
      <button type="button" className={styles.link} onClick={() => onChange({ q: params.q })}>
        ล้างทั้งหมด
      </button>
    </div>
  )
}
