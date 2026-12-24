import { SearchBar } from './SearchBar.tsx'
import styles from './SearchPage.module.css'
import { useCourseSearch, type CourseSearchParams } from './useCourseSearch.ts'

type SearchPageProps = {
  params: CourseSearchParams
  onChange: (params: CourseSearchParams) => void
}

export function SearchPage({ params, onChange }: SearchPageProps) {
  const { data } = useCourseSearch(params)

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>ค้นหาวิชา</h1>
      <SearchBar q={params.q ?? ''} onSearch={(q) => onChange({ ...params, q: q || undefined })} />
      {/* SCRUM-21/T8 puts the filters here. */}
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
