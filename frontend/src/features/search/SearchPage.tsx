import { SearchBar } from './SearchBar.tsx'
import { SearchFilters, SelectedFilters } from './SearchFilters.tsx'
import styles from './SearchPage.module.css'
import { SearchResults } from './SearchResults.tsx'
import type { CourseSearchParams } from './searchParams.ts'
import { useCourseSearch } from './useCourseSearch.ts'

type SearchPageProps = {
  params: CourseSearchParams
  offset: number
  onChange: (params: CourseSearchParams) => void
  onPageChange: (offset: number) => void
  /** The filter screen has its own history entry, so the back button closes it. */
  filtersOpen: boolean
  onOpenFilters: () => void
  onCloseFilters: () => void
  onSaveFilters: (params: CourseSearchParams) => void
}

export function SearchPage({
  params,
  offset,
  onChange,
  onPageChange,
  filtersOpen,
  onOpenFilters,
  onCloseFilters,
  onSaveFilters,
}: SearchPageProps) {
  const { data, isPending, isFetching, isError, error, refetch } = useCourseSearch(params, offset)

  return (
    <>
      {filtersOpen && (
        <SearchFilters params={params} onBack={onCloseFilters} onSave={onSaveFilters} />
      )}
      {/* Hidden, not removed, so text typed but not yet searched is still there afterwards. */}
      <main className={styles.page} hidden={filtersOpen}>
        <h1 className={styles.title}>ค้นหาวิชา</h1>
        <div className={styles.controls}>
          <button
            type="button"
            className={styles.filterToggle}
            aria-label="ตัวกรอง"
            onClick={onOpenFilters}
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
          <SearchResults
            data={data}
            isPending={isPending}
            isFetching={isFetching}
            isError={isError}
            error={error}
            hasConditions={Object.values(params).some((value) => value !== undefined)}
            onRetry={() => void refetch()}
            onPageChange={onPageChange}
          />
        </section>
      </main>
    </>
  )
}
