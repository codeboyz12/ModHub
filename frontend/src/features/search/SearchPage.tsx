import { useState } from 'react'
import { SearchBar } from './SearchBar.tsx'
import { SearchFilters, SelectedFilters } from './SearchFilters.tsx'
import styles from './SearchPage.module.css'
import type { CourseSearchParams } from './searchParams.ts'
import { useCourseSearch } from './useCourseSearch.ts'

type SearchPageProps = {
  params: CourseSearchParams
  onChange: (params: CourseSearchParams) => void
}

export function SearchPage({ params, onChange }: SearchPageProps) {
  const [filtersOpen, setFiltersOpen] = useState(false)
  const { data } = useCourseSearch(params)

  if (filtersOpen) {
    return (
      <SearchFilters
        params={params}
        onBack={() => setFiltersOpen(false)}
        onSave={(next) => {
          setFiltersOpen(false)
          onChange(next)
        }}
      />
    )
  }

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>ค้นหาวิชา</h1>
      <div className={styles.controls}>
        <button
          type="button"
          className={styles.filterToggle}
          aria-label="ตัวกรอง"
          onClick={() => setFiltersOpen(true)}
        >
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path
              d="M4 8h8m4 0h4M4 16h4m4 0h8M14 6a2 2 0 1 0 0 4 2 2 0 0 0 0-4ZM10 14a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
        </button>
        <SearchBar q={params.q ?? ''} onSearch={(q) => onChange({ ...params, q: q || undefined })} />
      </div>
      <SelectedFilters params={params} onChange={onChange} />
      <section aria-labelledby="results-title">
        <h2 id="results-title" className={styles.subtitle}>
          รายวิชา
        </h2>
        {/* SCRUM-21/T9 replaces the count with the course cards and their states. */}
        <p role="status">{data && `พบ ${data.total} วิชา`}</p>
      </section>
    </main>
  )
}
