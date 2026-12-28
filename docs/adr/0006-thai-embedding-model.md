# 0006 Embedding model for Thai course search: multilingual-e5-small

Status: Accepted when the pull request of SCRUM-21 T10 (SCRUM-74) merges, 2026-12-27. Answers SCRUM-21 AC4.

## Context
Semantic search (SCRUM-22 embeddings, SCRUM-23 search) needs an embedding model that understands Thai, runs on the CPU of the production VM (architecture §3), and fixes the vector size of `course_embeddings.embedding` (`docs/erd.md`). Students describe what they want in their own words, so a query often shares no word with the course name. The S1 keyword search only matches substrings of the code, the names and the instructor name, and a Thai sentence has no spaces, so it is one long "word" that matches almost nothing.

This spike compared three models that are open, multilingual and run on a CPU, on the 30 demo courses of `backend/seed/courses_mth.csv` (SCRUM-19 T5). No application code and no dependency was added: the models ran in a throwaway environment outside `backend/pyproject.toml` (SCRUM-21 design §9).

## Method
- **Course text:** `name_th`, `name_en` and `detail` joined with spaces, the text `course_embeddings` would embed. Embeddings normalised, ranked by cosine similarity.
- **Queries:** 30 queries written as a student might type them, each with the courses that should come first (table below). 25 are Thai, mostly said differently from the course text, one has a typo, and 5 are English or Thai mixed with English.
- **Quality:** hit@1 and hit@3 (a relevant course is first, or in the top 3) and MRR@10 (mean of 1 / rank of the first relevant course).
- **Cost:** on an Apple M1, CPU only, with PyTorch limited to 2 threads to stand in for a small VM: time to embed one query (median and slowest of the 30, after a warm-up), time to embed the 30 courses, peak memory of the process, and the download size.
- **Baseline:** the S1 keyword rule, run on the same queries.
- Software: Python 3.12.16, sentence-transformers 6.3.0, transformers 5.27.1, torch 2.11.0. The e5 models get the `query: ` and `passage: ` prefixes their model cards ask for.

## Results

| | Keyword (S1) | multilingual-e5-small | multilingual-e5-base | bge-m3 |
|---|---|---|---|---|
| Vector size | none | **384** | 768 | 1024 |
| hit@1 | 6.7% | **86.7%** | **86.7%** | 83.3% |
| hit@3 | 6.7% | **100%** | **100%** | 93.3% |
| MRR@10 | 0.067 | **0.928** | **0.928** | 0.893 |
| One query, median / slowest | | **14 / 17 ms** | 47 / 53 ms | 123 / 155 ms |
| 30 courses | | under 2 s | under 2 s | 27 s |
| Peak memory of the process | | **0.86 GB** | 1.1 GB | 1.6 GB |
| Download | | **0.47 GB** | 1.1 GB | 2.3 GB of weights; 4.3 GB was downloaded |

- The keyword rule found only the two English queries whose words are in a course name (`machine learning`, `optimization`). Every Thai query found nothing.
- e5-small and e5-base tie on every quality number. They miss the first place on different queries, but always have a relevant course in the top 3.
- bge-m3 missed the top 3 twice ("พิสูจน์ว่าโปรแกรมทำงานถูกต้อง" and "คอมพิวเตอร์กราฟิก"). It was also the slowest by far. With all 8 threads one query took 4 s, probably because the machine ran short of memory.
- The memory figures include PyTorch and sentence-transformers, which take 0.36 GB before any model is loaded.

## Decision
- **Model: `intfloat/multilingual-e5-small`**, MIT licence. Vector size **384**, cosine distance.
- Embed `name_th`, `name_en` and `detail` of a course as `passage: <text>`, and the student's query as `query: <text>`, both normalised. The model reads at most 512 tokens; course texts are far shorter.
- `course_embeddings.model` stores the model name, so a later change of model is visible in the data.

## Consequences
- `course_embeddings.embedding` is `vector(384)` with an HNSW index (SCRUM-22). `docs/erd.md` records it.
- **The query of a semantic search is embedded inside the request.** Course embeddings are still made by the scheduled job, never in a request, but the student's text can only be embedded when it arrives. So the api process loads the model: about 0.9 GB more memory with PyTorch, and about 15 ms per search on the M1. That fits the 300 ms of SCRUM-21 R13, but the production VM must have the memory. Architecture §3.4 and §4 now say so.
- A smaller runtime (ONNX, int8) may cut the memory. Adding any package is SCRUM-22's work and an Ask first item.
- Changing the model later means a migration of the vector size and a new embedding of every course. The table keeps it out of `courses`, so the daily sync is not touched.

## Alternatives considered
- **multilingual-e5-base:** the same quality on this set, but three times slower per query, twice the vector size and twice the download. It is the first fallback if real course texts show e5-small missing too often.
- **bge-m3:** the lowest quality here, nine times slower per query, 27 s for 30 courses and the largest download. Its 8,192-token input is not needed for short course texts.
- **A hosted embedding API:** not tested. The architecture puts the model on the VM's CPU, and an API would add a vendor, a cost per call, a key to manage and course text leaving the system.
- **Keyword search only:** 2 of 30 queries found a relevant course.

## Not verified
- **30 courses and 30 queries are a small set,** and two models reach the ceiling of hit@3. When the registrar's real course texts arrive (SCRUM-150), run the same comparison on them before SCRUM-23 ships, and add queries that tell e5-small from e5-base.
- **The numbers come from an Apple M1,** not the production VM. Times are useful to compare the models with each other, not as production figures.
- **Staging may not have the memory.** Staging runs on Render's free web service (ADR 0004), and the api would need about 0.9 GB more. SCRUM-22 checks the memory limit of that service before the model goes into the api image.

## Queries and the rank of the first relevant course
"–" means the keyword rule found no course. A rank above 5 was not recorded.

| # | Query | Relevant | e5-small | e5-base | bge-m3 | Keyword |
|---|---|---|---|---|---|---|
| 1 | อยากเรียนเกี่ยวกับ AI | MTH355 | 1 | 1 | 1 | – |
| 2 | วิชาที่ช่วยทำนายยอดขาย | MTH431, MTH338 | 1 | 2 | 2 | – |
| 3 | ความปลอดภัยของการจ่ายเงินออนไลน์ | MTH461 | 1 | 1 | 1 | – |
| 4 | ตรวจจับและแก้ข้อมูลที่ส่งผิดพลาด | MTH412 | 2 | 1 | 1 | – |
| 5 | อยากทำงานบริษัทประกัน | MTH442 | 1 | 1 | 1 | – |
| 6 | หาเส้นทางที่สั้นที่สุด | MTH342, MTH425 | 3 | 1 | 3 | – |
| 7 | วางแผนการผลิตให้ได้กำไรมากที่สุด | MTH344 | 1 | 1 | 1 | – |
| 8 | จำลองคิวคนไข้ในโรงพยาบาล | MTH362, MTH364 | 1 | 1 | 1 | – |
| 9 | โรคระบาดแพร่กระจายยังไง | MTH351 | 1 | 1 | 1 | – |
| 10 | ราคาหุ้นและการลงทุน | MTH451, MTH364 | 1 | 1 | 1 | – |
| 11 | แบ่งกลุ่มลูกค้าตามพฤติกรรม | MTH436 | 1 | 1 | 1 | – |
| 12 | ทดลองว่าหน้าเว็บแบบไหนคนกดมากกว่า | MTH332 | 2 | 2 | 1 | – |
| 13 | เตรียมตัวเรียนต่อปริญญาโทคณิตบริสุทธิ์ | MTH321, MTH314, MTH421 | 1 | 1 | 1 | – |
| 14 | พิสูจน์ว่าโปรแกรมทำงานถูกต้อง | MTH315 | 2 | 1 | 5 | – |
| 15 | การกระจายความร้อนในแผ่นโลหะ | MTH328 | 1 | 1 | 1 | – |
| 16 | การสั่นของสปริงกับวงจรไฟฟ้า | MTH241 | 1 | 1 | 1 | – |
| 17 | ย่อขนาดไฟล์รูปภาพด้วยเมทริกซ์ | MTH211 | 1 | 1 | 1 | – |
| 18 | จำนวนเฉพาะ | MTH311 | 1 | 1 | 1 | – |
| 19 | ทดสอบสมมติฐานทางสถิติ | MTH335 | 1 | 1 | 1 | – |
| 20 | ตั้งราคาแข่งกับบริษัทคู่แข่ง | MTH348 | 1 | 1 | 1 | – |
| 21 | ทรงกลมกับโดนัทต่างกันยังไงในทางคณิต | MTH421 | 1 | 3 | 1 | – |
| 22 | คอมพิวเตอร์กราฟิก | MTH425 | 1 | 2 | 4 | – |
| 23 | เลขตรวจสอบในบาร์โค้ด | MTH311 | 1 | 1 | 2 | – |
| 24 | หาคำตอบโดยประมาณด้วยคอมพิวเตอร์ | MTH224 | 1 | 1 | 1 | – |
| 25 | วิเคราะห์แบบสอบถามที่มีหลายข้อ | MTH436, MTH335 | 1 | 1 | 1 | – |
| 26 | ความน่าจะปน (typo) | MTH232 | 1 | 1 | 1 | – |
| 27 | machine learning | MTH355 | 1 | 1 | 1 | 1 |
| 28 | optimization | MTH344, MTH446 | 1 | 1 | 1 | 1 |
| 29 | neural network กับ gradient descent | MTH355, MTH446 | 1 | 1 | 1 | – |
| 30 | forecasting electricity demand | MTH431 | 1 | 1 | 1 | – |
