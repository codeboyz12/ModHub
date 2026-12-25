import { Link } from '@tanstack/react-router'
import { useState, type ReactNode } from 'react'
import iconCalendar from '../../assets/icon-calendar.svg'
import iconStar from '../../assets/icon-star.svg'
import styles from './CourseDetailPage.module.css'
import {
  formatDayName,
  formatSectionSummary,
  formatTimeRange,
} from './formatSection.ts'
import { isCourseNotFound, useCourse } from './useCourse.ts'

type DetailTab = 'details' | 'posts'

export interface CourseDetailPageProps {
  courseId: string
  favoriteSlot?: ReactNode
}

export function CourseDetailPage({
  courseId,
  favoriteSlot,
}: CourseDetailPageProps) {
  const [activeTab, setActiveTab] = useState<DetailTab>('details')
  const {
    data: course,
    isPending,
    isFetching,
    isError,
    error,
    isInvalidId,
    refetch,
  } = useCourse(courseId)

  if (isInvalidId || (!course && isError && isCourseNotFound(error))) {
    return (
      <main className={styles.page}>
        <div className={styles.stateCard} role="status">
          <h1 className={styles.stateTitle}>ไม่พบรายวิชานี้</h1>
          <p className={styles.stateText}>
            ไม่พบข้อมูลรายวิชาที่คุณค้นหา หรือรหัสวิชาไม่ถูกต้อง
          </p>
          <Link className={styles.backButton} to="/search">
            กลับไปหน้าค้นหาวิชา
          </Link>
        </div>
      </main>
    )
  }

  if (isPending) {
    return (
      <main className={styles.page}>
        <div className={styles.stateCard} role="status" aria-busy="true">
          <p className={styles.stateTitle}>กำลังโหลดรายละเอียดวิชา...</p>
        </div>
      </main>
    )
  }

  if (!course) {
    return (
      <main className={styles.page}>
        <div className={styles.stateCard} role="alert">
          <h1 className={styles.stateTitle}>ไม่สามารถโหลดข้อมูลรายวิชาได้</h1>
          <p className={styles.stateText}>
            เกิดข้อผิดพลาดระหว่างดึงข้อมูล กรุณาลองใหม่อีกครั้ง
          </p>
          <div className={styles.stateActions}>
            <button
              type="button"
              className={styles.retryButton}
              disabled={isFetching}
              aria-busy={isFetching}
              onClick={() => void refetch()}
            >
              {isFetching ? 'กำลังโหลด...' : 'ลองใหม่อีกครั้ง'}
            </button>
            <Link className={styles.backButton} to="/search">
              กลับไปหน้าค้นหาวิชา
            </Link>
          </div>
        </div>
      </main>
    )
  }

  const primaryName = course.name_en || course.name_th
  const ratingText =
    course.average_rating === null
      ? 'ยังไม่มีรีวิว'
      : `${course.average_rating.toFixed(1)} (${course.review_count} รีวิว)`
  const instructors = Array.from(
    new Set(
      course.sections
        .map((section) => section.instructor_name?.trim())
        .filter((name): name is string => Boolean(name)),
    ),
  )
  const instructorSummary =
    instructors.length === 0
      ? 'ยังไม่ระบุผู้สอน'
      : instructors.length === 1
        ? instructors[0]
        : `${instructors[0]} (+อีก ${instructors.length - 1} ท่าน)`
  const scheduleSummary = formatSectionSummary(course.sections)
  const detailText = course.detail?.trim() ?? ''

  return (
    <main className={styles.page}>
      <nav className={styles.breadcrumb} aria-label="นำทางกลับ">
        <Link className={styles.backLink} to="/search">
          ← รายวิชา
        </Link>
      </nav>

      <article className={styles.container}>
        <header className={styles.hero}>
          <div className={styles.heroTop}>
            <div className={styles.codeRow}>
              <h1 className={styles.code}>{course.code}</h1>
              <span className={styles.rating}>
                <img
                  className={styles.icon}
                  src={iconStar}
                  alt=""
                  width={18}
                  height={18}
                />
                <span>{ratingText}</span>
              </span>
            </div>
            <div className={styles.favoriteSlot} data-testid="favorite-slot">
              {favoriteSlot}
            </div>
          </div>

          <div className={styles.nameBlock}>
            <p className={styles.primaryName}>
              {primaryName} ({course.credits} หน่วยกิต)
            </p>
            {course.name_en && (
              <p className={styles.secondaryName}>({course.name_th})</p>
            )}
          </div>

          <dl className={styles.heroMeta}>
            <div className={styles.heroMetaRow}>
              <dt>ภาควิชา</dt>
              <dd>{course.department}</dd>
            </div>
            <div className={styles.heroMetaRow}>
              <dt>อาจารย์ผู้สอน</dt>
              <dd>{instructorSummary}</dd>
            </div>
            <div className={styles.heroMetaRow}>
              <dt>เวลา</dt>
              <dd>{scheduleSummary}</dd>
            </div>
          </dl>
        </header>

        <div className={styles.sheet}>
          <div
            className={styles.tabs}
            role="tablist"
            aria-label="หมวดหมู่รายละเอียดวิชา"
          >
            <button
              id="tab-posts"
              type="button"
              role="tab"
              className={styles.tab}
              aria-selected={activeTab === 'posts'}
              aria-controls="panel-posts"
              data-active={activeTab === 'posts'}
              onClick={() => setActiveTab('posts')}
            >
              โพสต์
            </button>
            <button
              id="tab-details"
              type="button"
              role="tab"
              className={styles.tab}
              aria-selected={activeTab === 'details'}
              aria-controls="panel-details"
              data-active={activeTab === 'details'}
              onClick={() => setActiveTab('details')}
            >
              รายละเอียดวิชา
            </button>
          </div>

          {activeTab === 'details' ? (
            <div
              id="panel-details"
              role="tabpanel"
              aria-labelledby="tab-details"
              className={styles.panel}
            >
              <section
                className={styles.section}
                aria-labelledby="course-description-heading"
              >
                <h2
                  id="course-description-heading"
                  className={styles.sectionHeading}
                >
                  รายละเอียดวิชา
                </h2>
                {detailText ? (
                  <p className={styles.description}>{course.detail}</p>
                ) : (
                  <p className={styles.emptyText}>ยังไม่มีคำอธิบายรายวิชา</p>
                )}
              </section>

              <section
                className={styles.section}
                aria-labelledby="course-sections-heading"
              >
                <h2
                  id="course-sections-heading"
                  className={styles.sectionHeading}
                >
                  กลุ่มเรียนและผู้สอน
                </h2>
                {course.sections.length > 0 ? (
                  <ul className={styles.sectionList}>
                    {course.sections.map((section) => (
                      <li
                        key={section.section_id}
                        className={styles.sectionItem}
                      >
                        <div className={styles.sectionHeader}>
                          <span className={styles.sectionBadge}>
                            Sec {section.section_no}
                          </span>
                          <span className={styles.sectionInstructor}>
                            {section.instructor_name ?? 'ยังไม่ระบุผู้สอน'}
                          </span>
                        </div>
                        <div className={styles.sectionTime}>
                          <img
                            className={styles.icon}
                            src={iconCalendar}
                            alt=""
                            width={18}
                            height={18}
                          />
                          <span>
                            {formatDayName(section.day_of_week)}{' '}
                            {formatTimeRange(
                              section.start_time,
                              section.end_time,
                            )}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className={styles.emptyText}>ยังไม่มีข้อมูลกลุ่มเรียน</p>
                )}
              </section>

              <section
                className={styles.section}
                aria-labelledby="course-reviews-heading"
              >
                <h2
                  id="course-reviews-heading"
                  className={styles.sectionHeading}
                >
                  รีวิวจากนักศึกษา
                </h2>
                <div className={styles.emptyBox}>
                  <p className={styles.emptyText}>ยังไม่มีรีวิวสำหรับวิชานี้</p>
                </div>
              </section>
            </div>
          ) : (
            <div
              id="panel-posts"
              role="tabpanel"
              aria-labelledby="tab-posts"
              className={styles.panel}
            >
              <section
                className={styles.section}
                aria-labelledby="course-posts-heading"
              >
                <h2
                  id="course-posts-heading"
                  className={styles.sectionHeading}
                >
                  โพสต์ของอาจารย์
                </h2>
                <div className={styles.emptyBox}>
                  <p className={styles.emptyText}>
                    ยังไม่มีโพสต์ประชาสัมพันธ์จากผู้สอน
                  </p>
                </div>
              </section>
            </div>
          )}
        </div>
      </article>
    </main>
  )
}
