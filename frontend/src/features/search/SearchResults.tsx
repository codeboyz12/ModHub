import { CourseCard } from '../course_detail/index.ts'
import { ApiError, type components } from '../../shared/api/index.ts'
import styles from './SearchResults.module.css'

type SearchResponse = components['schemas']['SearchResponse']

export type SearchResultsProps = {
  data?: SearchResponse
  isPending: boolean
  isFetching: boolean
  isError: boolean
  error: unknown
  /** The user searched for something or chose a filter. */
  hasConditions: boolean
  onRetry: () => void
  onPageChange: (offset: number) => void
}

const SKELETON_COUNT = 3

export function SearchResults({
  data,
  isPending,
  isFetching,
  isError,
  error,
  hasConditions,
  onRetry,
  onPageChange,
}: SearchResultsProps) {
  if (isPending || (!data && isFetching)) {
    return (
      <div className={styles.loading} role="status" aria-busy="true">
        <p className={styles.loadingText}>กำลังค้นหารายวิชา...</p>
        <div className={styles.skeletonList} aria-hidden="true">
          {Array.from({ length: SKELETON_COUNT }, (_, index) => (
            <div key={index} className={styles.skeletonCard}>
              <div className={`${styles.skeletonLine} ${styles.skeletonCode}`} />
              <div className={`${styles.skeletonLine} ${styles.skeletonTitle}`} />
              <div className={`${styles.skeletonLine} ${styles.skeletonMeta}`} />
              <div className={`${styles.skeletonLine} ${styles.skeletonDetail}`} />
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (!data && isError) {
    // Without a search or a filter there is nothing for the user to correct.
    const isValidationError =
      hasConditions && error instanceof ApiError && error.problem.code === 'validation_error'

    return (
      <div className={styles.stateCard} role="alert">
        <h3 className={styles.stateTitle}>
          {isValidationError ? 'เงื่อนไขการค้นหาไม่ถูกต้อง' : 'ไม่สามารถโหลดรายวิชาได้'}
        </h3>
        <p className={styles.stateText}>
          {isValidationError
            ? 'กรุณาตรวจสอบคำค้นหาหรือตัวกรอง'
            : 'เกิดข้อผิดพลาดระหว่างค้นหา กรุณาลองใหม่อีกครั้ง'}
        </p>
        {/* The same search would be refused again. */}
        {!isValidationError && (
          <button type="button" className={styles.primaryButton} onClick={onRetry}>
            ลองใหม่อีกครั้ง
          </button>
        )}
      </div>
    )
  }

  if (!data) {
    return null
  }

  const limit = Math.max(1, data.limit)
  const hasPrev = data.offset > 0
  const hasNext = data.offset + limit < data.total
  const showPagination = data.total > limit || data.offset > 0

  return (
    <div className={styles.container}>
      <p className={styles.summary} role="status">
        {`พบ ${data.total} วิชา`}
      </p>

      {data.items.length === 0 ? (
        data.total === 0 ? (
          <div className={styles.stateCard}>
            <h3 className={styles.stateTitle}>ไม่พบรายวิชาที่ตรงกับเงื่อนไข</h3>
            <p className={styles.stateText}>ลองเปลี่ยนคำค้นหาหรือปรับตัวกรองใหม่</p>
          </div>
        ) : data.offset > 0 ? (
          <div className={styles.stateCard}>
            <h3 className={styles.stateTitle}>ไม่มีรายวิชาในหน้านี้</h3>
            <p className={styles.stateText}>จำนวนผลลัพธ์น้อยกว่าหน้าที่เลือกไว้</p>
            <button
              type="button"
              className={styles.primaryButton}
              onClick={() => onPageChange(0)}
            >
              กลับไปหน้าแรก
            </button>
          </div>
        ) : null
      ) : (
        <>
          <ul className={styles.list} aria-label="ผลการค้นหารายวิชา">
            {data.items.map((course) => (
              <li key={course.course_id}>
                <CourseCard course={course} />
              </li>
            ))}
          </ul>

          {showPagination && (
            <nav className={styles.pagination} aria-label="เปลี่ยนหน้าผลการค้นหา">
              <button
                type="button"
                className={styles.pageButton}
                disabled={!hasPrev}
                onClick={() => onPageChange(Math.max(0, data.offset - limit))}
              >
                ก่อนหน้า
              </button>
              <span className={styles.pageInfo}>
                {`แสดง ${data.offset + 1}–${Math.min(data.total, data.offset + data.items.length)} จาก ${data.total}`}
              </span>
              <button
                type="button"
                className={styles.pageButton}
                disabled={!hasNext}
                onClick={() => onPageChange(data.offset + limit)}
              >
                ถัดไป
              </button>
            </nav>
          )}
        </>
      )}
    </div>
  )
}
