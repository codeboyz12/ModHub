import { Link } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import iconCalendar from '../../assets/icon-calendar.svg'
import iconStar from '../../assets/icon-star.svg'
import type { components } from '../../shared/api/index.ts'
import styles from './CourseCard.module.css'
import { formatSectionSummary } from './formatSection.ts'

type CourseCardData = components['schemas']['CourseCard']

export interface CourseCardProps {
  course: CourseCardData
  favoriteSlot?: ReactNode
}

export function CourseCard({ course, favoriteSlot }: CourseCardProps) {
  const title = course.name_en || course.name_th
  const firstSection = course.sections[0]
  const instructorName = firstSection?.instructor_name ?? null
  const instructorText = instructorName
    ? `สอนโดย ${instructorName}`
    : 'ยังไม่ระบุผู้สอน'
  const schedule = firstSection
    ? formatSectionSummary([firstSection])
    : formatSectionSummary([])
  const extraSections =
    course.sections.length > 1 ? course.sections.length - 1 : 0
  const rating =
    course.average_rating === null
      ? 'ยังไม่มีรีวิว'
      : `${course.average_rating.toFixed(1)} (${course.review_count} รีวิว)`

  return (
    <article className={styles.card}>
      <Link
        className={styles.link}
        to="/courses/$courseId"
        params={{ courseId: String(course.course_id) }}
      >
        <div className={styles.info}>
          <h3 className={styles.code}>{course.code}</h3>
          <p className={styles.title}>{title}</p>
          <p className={styles.meta}>
            {instructorText}
            {' · '}
            <span className={styles.nowrap}>{`${course.credits} หน่วยกิต`}</span>
          </p>
        </div>
        <div className={styles.details}>
          <div className={styles.detailRow}>
            <img
              className={styles.icon}
              src={iconCalendar}
              alt=""
              width={20}
              height={20}
            />
            <span>
              {schedule}
              {extraSections > 0 && (
                <>
                  {' '}
                  <span className={styles.nowrap}>
                    {`(+อีก ${extraSections} กลุ่ม)`}
                  </span>
                </>
              )}
            </span>
          </div>
          <div className={styles.detailRow}>
            <img
              className={styles.icon}
              src={iconStar}
              alt=""
              width={20}
              height={20}
            />
            <span>{rating}</span>
          </div>
        </div>
      </Link>
      <div className={styles.favoriteSlot} data-testid="favorite-slot">
        {favoriteSlot}
      </div>
    </article>
  )
}
