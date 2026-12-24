import { useEffect, useRef, type FormEvent } from 'react'
import styles from './SearchBar.module.css'

// The limit of `q` in docs/api/openapi.yaml.
const MAX_LENGTH = 300

type SearchBarProps = {
  q: string
  onSearch: (q: string) => void
}

export function SearchBar({ q, onSearch }: SearchBarProps) {
  const inputRef = useRef<HTMLInputElement>(null)

  // The URL can change without this form, for example with the back button.
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.value = q
    }
  }, [q])

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSearch(inputRef.current?.value.trim() ?? '')
  }

  function handleClear() {
    if (inputRef.current) {
      inputRef.current.value = ''
    }
    onSearch('')
  }

  return (
    <form role="search" className={styles.form} onSubmit={handleSubmit}>
      <div className={styles.field}>
        <input
          ref={inputRef}
          type="text"
          enterKeyHint="search"
          className={styles.input}
          defaultValue={q}
          maxLength={MAX_LENGTH}
          aria-label="คำค้นหา"
          placeholder="รหัสวิชา ชื่อวิชา หรือชื่ออาจารย์"
        />
        <button type="submit" className={styles.submit} aria-label="ค้นหา">
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path
              d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14Zm5 12 4 4"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
            />
          </svg>
        </button>
      </div>
      <button type="button" className={styles.clear} onClick={handleClear}>
        ยกเลิก
      </button>
    </form>
  )
}
