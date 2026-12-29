# คู่มืออ่านและรีวิว API contract

ไฟล์ที่อธิบาย: [`openapi.yaml`](./openapi.yaml)
สำหรับ: ทุกคนที่รีวิว pull request ที่แก้ contract โดยเฉพาะคนที่ยังไม่เคยใช้ OpenAPI

## 1. Contract คืออะไร และทำไมเขียนก่อนโค้ด

Contract คือข้อตกลงระหว่าง frontend กับ backend ว่ามี endpoint อะไรบ้าง ต้องส่งอะไรไป และจะได้อะไรกลับมา ทั้งตอนสำเร็จและตอน error เขียนด้วยรูปแบบมาตรฐานชื่อ OpenAPI 3.1

โปรเจกต์นี้เขียน contract **ก่อน** เขียนโค้ด (design-first) เพราะ:
- frontend สร้างหน้าเว็บกับข้อมูลจำลอง (MSW) ได้ทันทีโดยไม่ต้องรอ backend
- tester เขียน acceptance test จาก contract ได้ทันที
- backend มีเป้าหมายชัดว่าต้องตอบอะไร และ contract test ใน CI จะเช็คว่าโค้ดตรงกับไฟล์นี้
- frontend สร้าง TypeScript types จากไฟล์นี้ (`npm run gen:api`) ถ้า contract ผิด types ก็ผิดตาม

**ดังนั้นการรีวิว contract สำคัญพอๆ กับการรีวิวโค้ด** ถ้าแก้ทีหลัง ต้องแก้ทั้ง frontend, backend และ test

## 2. อ่านไฟล์ยังไง

ไฟล์แบ่งเป็น 4 ส่วนใหญ่:

| ส่วน | มีอะไร |
|---|---|
| `info` | ชื่อ เวอร์ชัน กติกา (conventions) และตาราง error code ทั้งหมด |
| `servers` | URL นำหน้า ที่นี่คือ `/api` ดังนั้น path `/auth/me` คือ URL จริง `/api/auth/me` |
| `paths` | endpoint ทั้งหมด แยกตาม path และ HTTP method |
| `components` | ของที่ใช้ซ้ำ: `schemas` (รูปร่างข้อมูล), `responses` (error ที่ใช้ร่วมกัน), `securitySchemes` (วิธียืนยันตัวตน) |

ตัวอย่างหนึ่ง endpoint พร้อมคำอธิบายทีละบรรทัด:

```yaml
  /auth/me:                       # path ต่อจาก /api → GET /api/auth/me
    get:                          # HTTP method
      operationId: getCurrentUser # ชื่อเฉพาะของ endpoint ใช้เป็นชื่อในโค้ดที่ generate
      tags: [auth]                # หมวดหมู่ ใช้จัดกลุ่มในหน้าเอกสาร
      summary: ...                # สรุปหนึ่งบรรทัด
      description: ...            # อธิบายว่าใช้ทำอะไร และทำไมออกแบบแบบนี้
      x-roles: [student, instructor, admin]   # ใครเรียกได้ (field ที่ทีมตั้งเอง ขึ้นต้นด้วย x-)
      security:
        - sessionCookie: []       # ต้องมี session cookie ถึงเรียกได้
      responses:
        '200':                    # สำเร็จ: ได้ CurrentUser
          content:
            application/json:
              schema: {$ref: '#/components/schemas/CurrentUser'}
        '401': {$ref: '#/components/responses/NotAuthenticated'}
        '500': {$ref: '#/components/responses/InternalError'}
```

`$ref` แปลว่า "ไปเอานิยามจากที่นี่มาใช้" ช่วยให้ไม่ต้องเขียนซ้ำ เช่น `#/components/schemas/CurrentUser` คือ schema ชื่อ `CurrentUser` ในส่วน `components`

คำใน schema ที่เจอบ่อย:

| คำ | ความหมาย |
|---|---|
| `type` | ชนิดข้อมูล: `string`, `integer`, `object`, `array` |
| `required` | field ที่ต้องมีเสมอ ถ้าไม่อยู่ในรายการนี้ แปลว่าอาจไม่มีก็ได้ |
| `enum` | ค่าที่อนุญาต เช่น role ต้องเป็น `student`, `instructor` หรือ `admin` |
| `const` | ต้องเป็นค่านี้ค่าเดียว เช่น error 401 มี `code` เป็น `not_authenticated` เสมอ |
| `pattern` | regular expression ที่ค่าต้องตรง |
| `minLength`, `maxLength`, `minimum`, `maximum` | ขอบเขตของความยาวหรือตัวเลข |
| `additionalProperties: false` | ห้ามส่ง field อื่นที่ไม่ได้ประกาศไว้ |
| `allOf` | รวมหลาย schema เข้าด้วยกัน เช่น Problem + ล็อก `status` และ `code` |

## 3. ทำไมออกแบบ endpoint แบบนี้

### `GET /health`
- **ใช้ทำอะไร:** ให้ Docker Compose, CI และขั้นตอน deploy รู้ว่าระบบพร้อมแล้ว
- **ทำไมเช็คฐานข้อมูลด้วย:** API ที่รันอยู่แต่ต่อฐานข้อมูลไม่ได้ ใช้งานจริงไม่ได้ ถ้าฐานข้อมูลไม่ตอบจะได้ `503`
- **ทำไมมี `version`:** ตอน deploy staging ระบบเก่าอาจยังตอบอยู่ ขั้นตอน deploy จะเช็คว่า `version` ตรงกับ commit ที่เพิ่ง deploy จึงรู้ว่าเวอร์ชันใหม่ขึ้นแล้วจริง
- **ทำไมเป็น public:** ไม่มีข้อมูลผู้ใช้ และเครื่องมือที่เรียกไม่มี session

### การ login ทั้งหมด (`/auth/*`)

ลำดับการทำงานกับ mock login ใน Sprint 1:

```
ผู้ใช้กด "เข้าสู่ระบบ"
  → GET  /api/auth/login              ตอบ 302 ส่งไปหน้า /login/mock
หน้า /login/mock
  → GET  /api/auth/mock/accounts      ได้รายชื่อบัญชีทดสอบ
ผู้ใช้เลือกบัญชี
  → POST /api/auth/mock/login         ส่ง {account_id} ได้ 200 + Set-Cookie
แอปโหลดหน้า
  → GET  /api/auth/me                 ได้ {id, name, role} แล้วเลือกเมนูตาม role
```

เมื่อเปลี่ยนเป็น KMUTT SSO (SCRUM-18):

```
ผู้ใช้กด "เข้าสู่ระบบ"
  → GET  /api/auth/login              ตอบ 302 ส่งไปหน้า login ของ KMUTT
KMUTT ส่งผู้ใช้กลับมา
  → callback endpoint (เพิ่มใน SCRUM-18)  ตั้ง cookie ตัวเดิม
แอปโหลดหน้า
  → GET  /api/auth/me                 เหมือนเดิมทุกอย่าง
```

**หัวใจคือ:** UI รู้จักแค่ `/auth/login`, `/auth/me` และ `/auth/logout` ส่วนที่ต่างกันระหว่าง mock กับ SSO ซ่อนอยู่หลัง `/auth/login` ทั้งหมด พอเปลี่ยน provider จึงไม่ต้องแก้ UI (SCRUM-16 R9, R13)

**ทำไมใช้ cookie แบบ HttpOnly แทน token ใน localStorage**
- JavaScript ในหน้าเว็บอ่าน cookie แบบ HttpOnly ไม่ได้ ถ้ามีช่องโหว่ XSS ผู้โจมตีก็ขโมย session ไม่ได้
- browser ส่ง cookie ให้เองทุก request ไม่ต้องเขียนโค้ดแนบ header
- SSO แทบทุกแบบจบด้วยการ redirect กลับมา ซึ่งเหมาะกับการตั้ง cookie
- `SameSite=Lax` ทำให้ browser ไม่ส่ง cookie ไปกับ POST ที่มาจากเว็บอื่น เป็นการป้องกัน CSRF

**ทำไม `redirect_to` ต้องเป็น path บนเว็บเราเท่านั้น**
ถ้ายอมรับ URL เต็ม คนร้ายส่งลิงก์ `.../api/auth/login?redirect_to=https://เว็บปลอม` ได้ ผู้ใช้ login กับเราจริง แล้วถูกส่งไปเว็บปลอมที่หน้าตาเหมือนกัน (open redirect) pattern จึงบังคับให้ขึ้นต้นด้วย `/` ตัวเดียว และห้าม `//` หรือ `/\` ซึ่ง browser ตีความเป็นเว็บอื่นได้

**ทำไม mock endpoints แยกออกมาและติด `x-provider: mock`**
บัญชีทดสอบมีไว้ใช้ตอนพัฒนาและบน staging เท่านั้น เมื่อเปิด SSO จริง endpoint พวกนี้ต้องตอบ `404` เพื่อไม่ให้ใครแอบ login เป็นบัญชีทดสอบได้

**ทำไม `POST /auth/logout` ตอบ `204` เสมอ**
- เป็น POST เพราะถ้าเป็น GET เว็บอื่นแค่ใส่รูป `<img src=".../logout">` ก็ทำให้ผู้ใช้หลุดได้
- ตอบ `204` แม้ไม่มี session เพราะผลที่ผู้ใช้ต้องการ (ไม่อยู่ในระบบ) เกิดขึ้นแล้ว การกดซ้ำหรือ session หมดอายุไม่ควรแสดง error

**ทำไม `GET /auth/me` ตอบ `401` ตอนยังไม่ login**
`401` บอกว่า "ยังไม่มีใคร login" เป็นสถานะปกติ ไม่ใช่ข้อผิดพลาด app shell จะแสดงเมนู public endpoint นี้คืนเฉพาะข้อมูลของคนที่เรียกเอง `id` เป็นค่าสุ่มที่ไม่ใช่รหัสนักศึกษา ตามกฎที่ห้ามเปิดเผยตัวตนนักศึกษา

### `GET /instructor/ping`
- **ใช้ทำอะไร:** พิสูจน์ว่า role guard ของ SCRUM-16 ทำงานจริง ก่อนจะมี endpoint ของอาจารย์จริงใน Sprint 3
- **ทำไมอยู่ใต้ `/instructor`:** AGENTS.md กำหนดว่าทุก endpoint ใต้ `/instructor` ต้องเช็ค role ก่อนทำอย่างอื่น การทดสอบที่ path นี้จึงทดสอบกฎนั้นตรงๆ
- **ทำไม admin ได้ `403`:** Sprint 1 ยังไม่มี super-user ถ้าภายหลังต้องการให้ admin เข้าได้ ต้องแก้ contract และ design ของ story นั้น

### การค้นหาและดูวิชา (`/courses/*`)

```
หน้าค้นหาโหลด
  → GET /api/courses/departments           รหัสภาควิชาสำหรับตัวกรอง
  → GET /api/courses/search                ไม่มีตัวกรอง = รายการวิชาทั้งหมด หน้าแรก
ผู้ใช้พิมพ์คำค้นหรือเลือกตัวกรอง
  → GET /api/courses/search?q=จริยธรรม&day=1&day=3&time=09:00-12:00
ผู้ใช้กดการ์ดวิชา
  → GET /api/courses/{course_id}           รายละเอียดวิชาและทุก section
```

- **ทำไมเป็น public ทั้งหมด:** ข้อมูลวิชาเป็นข้อมูลสาธารณะ และ "ค้นหาวิชา" เป็นเมนูที่เห็นได้แม้ยังไม่ login (SCRUM-14 R8)
- **ใครเห็นวิชาไหนในผลค้นหา (SCRUM-21 R14, R15):** นักศึกษาที่ login และระบบรู้สาขาวิชา (programme) เห็นเฉพาะวิชาที่เปิดให้สาขาของตัวเองหรือเปิดให้ทุกสาขา และ `total` ก็นับเฉพาะวิชาเหล่านั้น คนอื่นเห็นทุกวิชาที่ตรงเงื่อนไข ได้แก่ นักศึกษาที่ระบบยังไม่รู้สาขา อาจารย์ admin และคนที่ยังไม่ login กรองเฉพาะ `GET /courses/search` ส่วน `GET /courses/departments` และ `GET /courses/{course_id}` ไม่กรองตามสาขา response ไม่มี id ของผู้ใช้และไม่มีสาขา
- **`security: [{}, {sessionCookie: []}]` แปลว่าอะไร:** แต่ละรายการใน `security` เป็นทางเลือก ผ่านทางใดทางหนึ่งก็พอ `{}` คือไม่ต้องมีอะไร `sessionCookie` คือมี session cookie จึงแปลว่า session เป็น optional เรียกได้ทั้งตอน login และไม่ login ถ้ามี session ผลลัพธ์อาจน้อยลง (เมื่อเป็นนักศึกษาที่รู้สาขา) ถ้า cookie หมดอายุหรือไม่ถูกต้อง backend ทำเหมือนไม่มี session คือได้ทุกวิชา ไม่ตอบ `401` frontend เรียกแบบเดียวกันทั้งสองกรณี เพราะ browser แนบ cookie ให้เอง
- **ทำไมไม่มี endpoint รายการวิชาแยก:** search ที่ไม่ใส่คำค้นและตัวกรองก็คือรายการวิชาอยู่แล้ว มี endpoint เดียวทำให้ทั้ง backend และ frontend มีโค้ดน้อยลง
- **ตัวกรองทำงานร่วมกันยังไง:** `q` กับ `dept` เช็คที่ตัววิชา ส่วน `day` กับ `time` ต้องเป็นจริงใน **section เดียวกัน** เช่น `day=1&time=09:00-12:00` วิชาที่มี section วันจันทร์ 09:00–12:00 ตรงเงื่อนไข แต่วิชาที่มี section วันจันทร์บ่ายกับวันอังคารเช้าไม่ตรง
- **เลือกหลายค่าในตัวกรองเดียว (SCRUM-21 Q5):** `dept`, `day` และ `time` ส่งซ้ำได้ เช่น `day=1&day=3` ค่าในตัวกรองเดียวกันเป็น "หรือ" ต่างตัวกรองเป็น "และ" เช่น `day=1&day=3&time=08:30-12:30` คือ section วันจันทร์หรือวันพุธที่อยู่ในช่วง 08:30–12:30 ส่งค่าเดิมซ้ำนับเป็นค่าเดียว ถ้ามีค่าใดค่าหนึ่งผิด เช่น `day=1&day=9` ตอบ `400` ระบุชื่อ parameter ส่วนรหัสภาควิชาที่ไม่มีวิชาแค่ไม่เจออะไร ไม่ใช่ error
- **ทำไมส่งซ้ำแทนการคั่นด้วยจุลภาค:** เป็นค่าเริ่มต้นของ OpenAPI (`style: form`, `explode: true`) FastAPI อ่านเป็น list ได้เลย และ `openapi-fetch` ฝั่ง frontend ส่ง array เป็นรูปแบบนี้ให้เอง ไม่ต้องเขียนโค้ดแยก
- **`time` แปลว่าอะไร:** section ต้องอยู่ในช่วงทั้งหมด คือเริ่มไม่ก่อนเวลาแรกและเลิกไม่หลังเวลาที่สอง ตรงกับการใช้งานแบบ "ฉันว่างช่วงนี้" ถ้าส่งหลายช่วง section ต้องอยู่ในช่วงใดช่วงหนึ่งทั้งหมด จึงไม่รวมช่วงที่ติดกัน เช่น section 11:00–14:00 ไม่ตรงทั้ง `08:30-12:30` และ `12:30-16:30` แม้ส่งมาทั้งสองช่วง
- **ทำไมการ์ดแสดงเฉพาะ section ที่ตรงตัวกรอง:** นักศึกษาเห็นทันทีว่า section ไหนเข้ากับเวลาที่ว่าง ถ้าอยากดูทุก section ให้เปิดหน้ารายละเอียดวิชา
- **ทำไม `average_rating` เป็น `null` ไม่ใช่ `0`:** ถ้าแสดง 0 คนจะเข้าใจว่าวิชาได้คะแนนแย่ ทั้งที่จริงยังไม่มีใครรีวิว UI จึงต้องแสดง "ยังไม่มีรีวิว" แทน ส่วนจำนวนรีวิวดูได้จาก `review_count`
- **ทำไม `q` ยาวได้ 300 ตัวอักษร:** เผื่อใช้ semantic search ในอนาคต ซึ่งผู้ใช้พิมพ์เป็นประโยคได้ เช่น "วิชาเลือกที่ไม่มีสอบปลายภาค" นับเป็น Unicode code point สระและวรรณยุกต์ไทยจึงนับแยกกัน เช่น "ที่" นับเป็น 3 แต่ 300 ก็ยังเหลือเฟือ
- **ทำไม `mode=semantic` ตอบ `501`:** frontend ใส่ปุ่มสลับโหมดได้ตั้งแต่ตอนนี้ พอ SCRUM-23 ทำ semantic search เสร็จ backend ก็แค่เลิกตอบ `501` ไม่ต้องแก้ contract `501` แปลว่า "ยังไม่ได้ทำ" ซึ่งต่างจาก error ที่เกิดเพราะผู้ใช้ส่งค่าผิด
- **แบ่งหน้ายังไง:** ใช้ `limit` (ค่าเริ่มต้น 20, สูงสุด 50 เพื่อไม่ให้ request เดียวหนักเกินไป) กับ `offset` (ข้ามไปกี่วิชา) ส่วน `total` บอกจำนวนวิชาที่ตรงเงื่อนไขทั้งหมด ใช้คำนวณจำนวนหน้า ลำดับผลลัพธ์คงที่ จึงไม่มีวิชาซ้ำหรือหายระหว่างหน้า ส่วนวิธีจัดอันดับให้ SCRUM-21 ตัดสิน
- **ทำไมมี `course_not_found` แยกจาก `not_found`:** UI แยกได้ว่าเป็นวิชาที่ไม่มีอยู่ หรือเป็น URL ที่ผิด จะได้แสดงข้อความให้ตรงกรณี
- **field ที่เป็น `null` ได้:** `name_en`, `detail` และ `instructor_name` อาจไม่มีข้อมูลจากทะเบียน field พวกนี้ส่งมาทุกครั้ง แต่ค่าอาจเป็น `null` frontend ต้องรองรับ

## 4. Error ทุกตัวหน้าตาเหมือนกัน

ทุก response ที่เป็น 4xx หรือ 5xx ใช้รูปแบบ RFC 9457 (เหตุผลอยู่ใน [ADR 0002](../adr/0002-error-format.md)):

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "One or more parameters are invalid.",
  "instance": "/api/auth/login",
  "code": "validation_error",
  "invalid_params": [
    {"name": "redirect_to", "in": "query", "reason": "must be a path on this site"}
  ]
}
```

| field | ความหมาย |
|---|---|
| `type` | ตอนนี้เป็น `about:blank` เสมอ |
| `title` | ชื่อของ HTTP status |
| `status` | ตัวเลขเดียวกับ HTTP status |
| `detail` | ประโยคสำหรับคนอ่าน ห้ามมีค่าที่ผู้ใช้ส่งมา และห้ามมี stack trace |
| `instance` | path ของ request ที่ผิดพลาด |
| `code` | **ค่าที่โค้ดใช้ตัดสินใจ** เช่น frontend เช็ค `code === "not_authenticated"` ห้ามเช็คจาก `title` หรือ `detail` เพราะข้อความอาจเปลี่ยน |
| `invalid_params` | มีเฉพาะตอน `validation_error` บอกว่า field ไหนผิด ส่งมาทางไหน และผิดเพราะอะไร |

**ทำไมห้ามใส่ค่าที่ผู้ใช้ส่งมาใน error:** ค่านั้นอาจเป็นชื่อคนหรือข้อมูลส่วนตัว และ error มักถูกเก็บใน log หรือแสดงบนหน้าจอ

ตาราง `code` ทั้งหมดอยู่ใน `info.description` ของ `openapi.yaml` ส่วน error ที่ใช้ร่วมกันอยู่ใน `components.responses` แต่ละตัวล็อก `status` และ `code` ด้วย `const` frontend จึงได้ type ที่แม่นยำ และ tester รู้ว่าต้องเจอ code อะไร

## 5. `x-roles` กับความปลอดภัย

- `x-roles` บอกว่าใครเรียก endpoint ได้ ใช้เป็นเอกสาร และใช้ใน test
- ตัวที่บังคับจริงคือ role guard ฝั่ง backend (SCRUM-16) ถ้าไม่ผ่าน guard จะได้ `401` (ยังไม่ login) หรือ `403` (login แล้วแต่ role ไม่ได้รับอนุญาต)
- การซ่อนเมนูใน frontend **ไม่ใช่** ความปลอดภัย ใครก็พิมพ์ URL หรือเรียก API ตรงได้ backend ต้องเช็คเองเสมอ

## 6. Checklist สำหรับรีวิว PR ที่แก้ contract

- [ ] ทุก endpoint มี `operationId`, `summary`, `description` และ `x-roles`
- [ ] ทุก endpoint มี response สำเร็จ และ error ทุกตัวที่เกิดได้ รวม `500`
- [ ] error ทุกตัวใช้ `$ref` ไปที่ `components/responses` (เป็น `application/problem+json`)
- [ ] endpoint ที่จำกัด role มี `security` และ `401` และถ้ามี role ที่เรียกไม่ได้ ต้องมี `403`
- [ ] endpoint public ที่ใช้ session ถ้ามี (`security: [{}, {sessionCookie: []}]`) ไม่มี `401` และ `description` บอกว่าผลลัพธ์ต่างกันยังไงเมื่อมีหรือไม่มี session
- [ ] ไม่มี field ไหนส่ง `student_id` หรือข้อมูลที่ระบุตัวนักศึกษาคนอื่น
- [ ] field ใหม่เป็น snake_case และ `required` ถูกต้อง
- [ ] ไม่เปลี่ยนความหมายของ `code` เดิม ไม่ลบหรือเปลี่ยนชื่อ field ที่มีคนใช้อยู่ (ถ้าจำเป็น ต้องตกลงกับทีมก่อน)
- [ ] ตรงกับ `specs/S<n>/<KEY>/design.md` ของ story นั้น
- [ ] `uvx openapi-spec-validator docs/api/openapi.yaml` ผ่าน
- [ ] ถ้ามีโฟลเดอร์ `frontend/` แล้ว: รัน `npm run gen:api` และ commit types ที่ได้ใน PR เดียวกัน

## 7. ดูเป็นหน้าเว็บ

อ่าน YAML ตรงๆ ยาก เปิด https://editor.swagger.io แล้ววางเนื้อหาของ `openapi.yaml` ลงไป จะเห็นทุก endpoint เป็นหน้าเว็บที่กดดูได้ (repo นี้เป็น public อยู่แล้ว จึงวางได้)
