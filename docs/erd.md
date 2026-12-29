# ERD: core tables

Every table of the platform, from `specs/S1/SCRUM-14/design.md` §4 (SCRUM-14 R1). SCRUM-14 creates none of them: each table's migration ships with the story that owns it. A Thai guide to reading this page and the reasons behind it is at the end.

Status of a table or column:
- **decided**: fixed by an approved requirement or answer.
- **proposed**: the suggested default of an open question in the owning story. That story decides, then updates this page.

## Diagram

```mermaid
erDiagram
    users ||--o{ auth_sessions : "signs in with"
    users |o--o{ sections : "teaches"
    courses ||--o{ sections : "has"
    courses ||--o{ course_programmes : "open to"
    users ||--o{ wishlists : "saves"
    courses ||--o{ wishlists : "saved in"
    users |o--o{ reviews : "writes"
    courses ||--o{ reviews : "has"
    courses ||--o{ promos : "has"
    users |o--o{ promos : "authors"
    courses ||--o| course_embeddings : "has"

    users {
        uuid user_id PK
        text external_id UK "provider subject, never returned except for mock accounts"
        text name
        text role "student, instructor or admin"
        text programme "nullable, server-internal"
        timestamptz created_at
    }
    auth_sessions {
        text token_hash PK "SHA-256 of the cookie value"
        uuid user_id FK
        timestamptz expires_at
        timestamptz created_at
    }
    courses {
        bigint course_id PK
        text code UK
        text name_th
        text name_en "nullable"
        text detail "nullable"
        text department
        smallint credits
        timestamptz created_at
        timestamptz updated_at
    }
    sections {
        bigint section_id PK
        bigint course_id FK
        text section_no
        uuid instructor_id FK "nullable"
        smallint day_of_week "1 Monday to 7 Sunday"
        time start_time
        time end_time
    }
    course_programmes {
        bigint course_id PK, FK
        text programme PK "same codes as users.programme"
    }
    wishlists {
        uuid student_id PK, FK
        bigint course_id PK, FK
        timestamptz created_at
    }
    reviews {
        bigint review_id PK
        bigint course_id FK
        uuid student_id FK "nullable, server-internal"
        smallint rating "1 to 5"
        text review_text "max 2000"
        timestamptz created_at
        timestamptz updated_at
    }
    promos {
        bigint promo_id PK
        bigint course_id FK
        uuid author_id FK "nullable"
        text title
        text body
        text image_path "nullable"
        timestamptz created_at
        timestamptz updated_at
    }
    course_embeddings {
        bigint course_id PK, FK
        text model
        text source_hash
        vector embedding "384, ADR 0006"
        timestamptz updated_at
    }
```

## Tables

Every timestamp is `timestamptz` (stored in UTC) with default `now()`. Every column is `NOT NULL` unless the table says null.

### users — SCRUM-16 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `user_id` | uuid | PK, default `gen_random_uuid()`. Returned as the opaque `id` of `/auth/me` |
| `external_id` | text | unique. The login provider's id: the test account now, the SSO subject later. Never logged, and never returned, with one exception: while the login provider is `mock`, `/auth/mock/accounts` returns it as `account_id`, for the invented test accounts only (SCRUM-16 design §9) |
| `name` | text | |
| `role` | text | check in (`student`, `instructor`, `admin`) |
| `programme` | text | null. Programme code of a student (SCRUM-19 Q9). Null for instructors, admins and students whose programme is not known. **Server-internal: never in a response or a log** |
| `created_at` | timestamptz | |

### auth_sessions — SCRUM-16 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `token_hash` | text | PK. SHA-256 of the session cookie value. The cookie value itself is never stored |
| `user_id` | uuid | FK `users`, on delete cascade. Index |
| `expires_at` | timestamptz | sign-in time + 8 hours, no renewal (SCRUM-16 Q2) |
| `created_at` | timestamptz | |

Expired rows are ignored when read and deleted at the user's next sign-in. No cleanup job in Sprint 1.

### courses — SCRUM-19 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `course_id` | bigint | PK, identity |
| `code` | text | unique, for example `CSS335` |
| `name_th` | text | |
| `name_en` | text | null |
| `detail` | text | null |
| `department` | text | department code, the `dept` search filter |
| `credits` | smallint | check `credits >= 0`, as the contract minimum |
| `created_at`, `updated_at` | timestamptz | |

### sections — SCRUM-19 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `section_id` | bigint | PK, identity |
| `course_id` | bigint | FK `courses`, on delete cascade |
| `section_no` | text | unique together with `course_id` |
| `instructor_id` | uuid | null, FK `users`, on delete set null (SCRUM-19 Q5). The import accepts only instructors' accounts; the database does not check the role |
| `day_of_week` | smallint | check 1–7, ISO: 1 is Monday |
| `start_time` | time | local time, Asia/Bangkok |
| `end_time` | time | check `end_time > start_time` |

### course_programmes — SCRUM-19 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `course_id` | bigint | PK part, FK `courses`, on delete cascade |
| `programme` | text | PK part. The same codes as `users.programme` |

A course without any row is open to every programme (SCRUM-19 R14, ADR 0005). Signed-in students with a known programme see only the courses open to it in search (SCRUM-21 R14); everyone else sees every course.

### wishlists — SCRUM-25 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `student_id` | uuid | PK part, FK `users`, on delete cascade. The primary key starts with it, so it also serves a student's wishlist (SCRUM-25 Q2). **Server-internal: never in a response or a log** |
| `course_id` | bigint | PK part, FK `courses`, on delete restrict (SCRUM-25 Q1). Index on its own, for the count per course (SCRUM-35) |
| `created_at` | timestamptz | default `now()` |

The database does not check that `student_id` belongs to a student; the endpoint of SCRUM-26 checks the role.

### reviews — SCRUM-30 (Sprint 1), decided
| Column | Type | Rules |
|---|---|---|
| `review_id` | bigint | PK, identity |
| `course_id` | bigint | FK `courses`, on delete restrict (SCRUM-30 Q4). Index on its own, for the reviews of a course (SCRUM-31) |
| `student_id` | uuid | null, FK `users`, on delete set null. **Server-internal: never in a response or a log** |
| `rating` | smallint | check 1–5 |
| `review_text` | varchar(2000) | |
| `created_at`, `updated_at` | timestamptz | |
| | | unique (`student_id`, `course_id`): one review per student per course |

### promos — SCRUM-34 (Sprint 4), proposed
| Column | Type | Rules |
|---|---|---|
| `promo_id` | bigint | PK, identity |
| `course_id` | bigint | FK `courses`, on delete cascade |
| `author_id` | uuid | null, FK `users`, on delete set null |
| `title` | text | |
| `body` | text | |
| `image_path` | text | null. Path in the promo images volume |
| `created_at`, `updated_at` | timestamptz | |

### course_embeddings — SCRUM-22 (Sprint 2), proposed
| Column | Type | Rules |
|---|---|---|
| `course_id` | bigint | PK, FK `courses`, on delete cascade |
| `model` | text | name of the embedding model |
| `source_hash` | text | hash of the course text that was embedded |
| `embedding` | vector(384) | `intfloat/multilingual-e5-small` (ADR 0006, SCRUM-74). HNSW index, cosine distance |
| `updated_at` | timestamptz | |

## Not stored
- Timetable plans: no table stores them, because the PO decided on 2026-12-22 that the timetable simulator (SCRUM-27) only draws plans in the browser and saves nothing. `sections` stays: search, course detail and the timetable all read day and time from it.

## Search indexes (SCRUM-21 T6, migration `0006_search_indexes`)
- btree: `courses.department`, `sections (day_of_week, start_time)`, `sections.instructor_id`
- GIN trigram (`pg_trgm`, `gin_trgm_ops`): `courses.code`, `courses.name_th`, `courses.name_en`, `users.name`. The keyword search matches with `ILIKE`, which these indexes support on the plain column. Thai text gets trigrams too.

## Conventions
- Table names are plural snake_case. `user` is a reserved word in PostgreSQL.
- A primary key is `<entity>_id`. A foreign key keeps the name of the key it points to, or a role name (`student_id`, `instructor_id`, `author_id`) when that says more.
- User keys are `uuid`; every other key is `bigint` identity.
- Extensions `vector` and `pg_trgm` are enabled by migration `0001_enable_extensions` (SCRUM-14 T5).

## Changing this ERD
- A table changes only in the pull request of the story that owns it, together with its Alembic migration. That pull request updates this page and turns "proposed" into "decided".
- Schema changes are an Ask-first item in `AGENTS.md`: a person approves before the migration is written.
- Stories add migrations in parallel. Keep one Alembic head: rebase onto the current head before merge.

## คำอธิบายสำหรับคนรีวิว

### วิธีอ่านแผนภาพ
- แต่ละกล่องคือหนึ่ง table บรรทัดในกล่องคือ column: ชนิดข้อมูล ชื่อ และ key
- **PK (primary key):** ค่าที่ไม่ซ้ำกันในแต่ละแถว ใช้ชี้แถวนั้น ถ้ามี PK สองตัวใน table เดียว (เช่น `wishlists`) แปลว่าใช้สอง column รวมกันเป็น key (composite key)
- **FK (foreign key):** column ที่ชี้ไปยัง PK ของอีก table เช่น `sections.course_id` ชี้ไปที่ `courses.course_id` ฐานข้อมูลจะไม่ยอมให้ชี้ไปยังแถวที่ไม่มีอยู่จริง
- **UK (unique key):** ค่าห้ามซ้ำ แต่ไม่ได้เป็น PK
- **เส้นเชื่อม** อ่านจากสัญลักษณ์ที่ปลายเส้น:

| สัญลักษณ์ | ความหมาย |
|---|---|
| `\|\|` | หนึ่งเสมอ |
| `\|o` | ศูนย์หรือหนึ่ง |
| `o{` | ศูนย์ หรือมากกว่า |
| `o\|` | ศูนย์หรือหนึ่ง (ฝั่งขวา) |

  ตัวอย่าง: `courses ||--o{ sections` อ่านว่า "หนึ่งวิชามี section ได้ตั้งแต่ศูนย์ขึ้นไป และทุก section เป็นของวิชาเดียวเสมอ"

- **on delete** คือสิ่งที่เกิดกับแถวลูกเมื่อแถวแม่ถูกลบ:
  - `cascade`: ลบแถวลูกตามไปด้วย
  - `restrict`: ไม่ยอมให้ลบแถวแม่ ถ้ายังมีแถวลูกอยู่
  - `set null`: เก็บแถวลูกไว้ แต่ล้างค่า FK เป็น null

### เหตุผลของการออกแบบ
- **`users.user_id` เป็น uuid แต่ table อื่นเป็นตัวเลข:** id ของผู้ใช้ถูกส่งออกไปใน `/auth/me` ถ้าเป็นเลขเรียง คนอื่นเดาได้ว่ามีผู้ใช้กี่คน และลองไล่เลขได้ uuid เดาไม่ได้ ส่วน id ของวิชาและ section เป็นข้อมูลสาธารณะอยู่แล้ว ใช้ตัวเลขที่สั้นและอ่านง่ายกว่า
- **`external_id` แยกจาก `user_id`:** `external_id` คือ id จากระบบ login ซึ่งต่อไปอาจเป็นรหัสนักศึกษา จึงเก็บไว้ใช้จับคู่ตอน login เท่านั้น ไม่ส่งออกไปและไม่เขียนลง log ตามกฎห้ามเปิดเผยตัวตนนักศึกษา มีข้อยกเว้นเดียว: ตอนที่ login provider เป็น `mock` endpoint `/auth/mock/accounts` จะส่งค่านี้ออกไปในชื่อ `account_id` เฉพาะบัญชีทดสอบที่แต่งขึ้น ส่วนการห้ามเขียนลง log ไม่มีข้อยกเว้น
- **`auth_sessions` เก็บแค่ hash ของ cookie:** ถ้าฐานข้อมูลรั่ว คนที่ได้ไปก็เอา hash มาใช้แทน cookie เพื่อเข้าระบบในนามคนอื่นไม่ได้ ระบบแค่ hash ค่าใน cookie ที่ส่งมาแล้วเทียบกับที่เก็บไว้ และการลบแถวก็ทำให้ logout ได้จริงฝั่ง server (SCRUM-16 R8)
- **`reviews.student_id` เป็น set null:** ถ้าบัญชีนักศึกษาถูกลบ รีวิวยังมีประโยชน์กับคนอื่น จึงเก็บเนื้อหาไว้แต่ตัดตัวตนออก และ column นี้ห้ามอยู่ใน response ใดๆ (SCRUM-30)
- **`wishlists` ใช้ `student_id` + `course_id` เป็น PK:** นักศึกษาหนึ่งคนบันทึกวิชาเดียวกันได้ครั้งเดียว key แบบนี้กันข้อมูลซ้ำได้โดยไม่ต้องมี id เพิ่ม และมี index แยกบน `course_id` ไว้นับว่าแต่ละวิชามีคนสนใจกี่คน (SCRUM-35)
- **ลบวิชาที่มี wishlist หรือรีวิวไม่ได้ (restrict):** กันการลบวิชาโดยไม่ตั้งใจ จนกว่าจะมีขั้นตอนลบวิชาที่ตกลงกันแล้ว (SCRUM-33) แต่ section ลบตามวิชาได้ (cascade) เพราะ section ไม่มีความหมายถ้าไม่มีวิชา
- **`course_programmes` เป็น table แยก:** เก็บว่าวิชาเปิดให้สาขาไหนลงได้ หนึ่งแถวต่อหนึ่งสาขา ถ้าวิชาไม่มีแถวเลยแปลว่าเปิดให้ทุกสาขา การ import แทนที่รายการของวิชานั้นทั้งชุด และลบวิชาแล้วแถวพวกนี้หายตามไปด้วย (ADR 0005)
- **`course_embeddings` แยกจาก `courses`:** sync ข้อมูลจากทะเบียนทุกวันจะเขียนทับแถวใน `courses` ส่วน job สร้าง embedding เขียนแยกกัน ทั้งสองจะไม่แย่งเขียนแถวเดียวกัน `source_hash` บอกว่าข้อความของวิชาไหนเปลี่ยน ต้องสร้าง embedding ใหม่ และเปลี่ยน model ได้โดยไม่แตะ `courses` (`docs/architecture.md` เดิมเขียนว่าเป็น column ใน `courses` แก้แล้วใน PR นี้)
- **ไม่มี table เก็บแผนตารางเรียน:** PO ตัดสินเมื่อ 2026-12-22 ว่าหน้าตารางเรียน (SCRUM-27) แค่วาดแผนให้ดูในหน้าเว็บ ไม่บันทึกข้อมูล จึงลบ `plans` และ `plan_sections` ออก แต่ยังเก็บ `sections` ไว้ เพราะการค้นหาด้วยวันและเวลา หน้ารายละเอียดวิชา และหน้าตารางเรียนเองต้องใช้วันและเวลาของแต่ละ section
- **เวลาใช้ `timestamptz`:** เก็บเป็น UTC ไม่สับสนเรื่อง timezone ตอนนับสถิติรายวัน ส่วนเวลาเรียน (`start_time`, `end_time`) เป็นเวลาท้องถิ่นของตารางเรียน จึงใช้ `time` ธรรมดา
- **check constraint** (rating 1–5, วัน 1–7, เวลาเลิกหลังเวลาเริ่ม): ให้ฐานข้อมูลกันข้อมูลผิดอีกชั้น แม้โค้ดจะ validate แล้วก็ตาม
- **ชื่อ table เป็นพหูพจน์:** `user` เป็นคำสงวนใน PostgreSQL ใช้ตรงๆ ต้องใส่เครื่องหมายคำพูดทุกครั้ง จึงใช้พหูพจน์ทั้งหมดให้เหมือนกัน
