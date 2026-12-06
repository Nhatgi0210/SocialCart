# Báo cáo kiểm thử và nghiệm thu M4 (QA-01)

- **Ngày kiểm tra:** `2026-12-06` (`Asia/Ho_Chi_Minh`)
- **Commit nền:** `ec77b63` + các thay đổi working tree chưa commit cho `DASH-01`, `UX-01`, `QA-01`, `DEMO-01`
- **Môi trường:** Windows, Python `3.11.18` (`.venv`), Node `24.14.0`, npm `11.9.0`
- **Giới hạn hạ tầng phiên này:**
  - Docker Desktop engine không chạy (`//./pipe/dockerDesktopLinuxEngine` unavailable) → không thể khởi động container MySQL `8.0.44` / Redis `7.4.7` cô lập trong phiên này; máy host chỉ có Wamp MySQL `9.1.0` trên cổng `3306` (ngoài baseline `8.0` và không được dùng thay thế).
  - Chrome remote debugging chưa bật (`DevToolsActivePort` không tồn tại) → phiên `browser` subagent **BLOCKED**.
  - Tài khoản test Facebook Page, Zalo OA, callback HTTPS công khai và Google Cloud billing cho Gemini (`HTTP 403`) chưa có → phạm vi live bên ngoài giữ trạng thái **BLOCKED**.

## 1. Kết quả kiểm tra tự động trong phiên `2026-12-06`

| Lệnh / Kiểm tra | Kết quả | Phạm vi |
| --- | --- | --- |
| `.venv\Scripts\python.exe -m pytest backend/tests -q -p no:cacheprovider` | **64 passed, 10 skipped**, 8 warnings (39.67s) | Unit/HTTP ASGI + `fakeredis`; 10 integration tests MySQL/Redis tự skip do thiếu `SC_TEST_DATABASE_URL` / `SC_TEST_REDIS_URL` |
| `.venv\Scripts\python.exe -m py_compile backend/dashboard-service/app/main.py` | **PASS** (exit 0) | Cú pháp Python `dashboard-service` |
| PowerShell parser check (`backup-db.ps1`, `restore-db.ps1`, `start-services.ps1`) | **PASS** (`PS_PARSE_OK`) | Cú pháp PowerShell 5.1; chưa chạy dump/restore thực tế do Docker MySQL 8 dừng |
| `npm.cmd --prefix frontend run lint` | **PASS** | ESLint `--max-warnings 0` |
| `npm.cmd --prefix frontend run typecheck` | **PASS** | TypeScript `tsc --noEmit` |
| `npm.cmd --prefix frontend run test -- --run` | **PASS** — 6 files, **34 passed** (11.32s) | Vitest + Testing Library + `axios-mock-adapter` (gồm 6 test mới trong `DashboardPage.test.tsx`) |
| `npm.cmd --prefix frontend run build` | **PASS** (7.85s) | `dist/assets/index-DTcEpQxA.js` 709.69 kB (cảnh báo chunk > 500 kB như baseline) |
| Prototype HTTP server + `browser` subagent (`UX-01`) | **BLOCKED** | Không kết nối được Chrome DevTools (`DevToolsActivePort` ENOENT); xem [prototype-review](prototype-review.md) |

## 2. Ma trận truy vết PRD (AC-01 – AC-32)

Trạng thái kết hợp kết quả phiên `2026-12-06` và bằng chứng local có ghi nhận ở [project-status](project-status.md). Các mục chạy qua mock HTTP hoặc `fakeredis` được ghi rõ **simulated**, không gộp thành **live**.

| AC | Task | Trạng thái | Loại kiểm chứng | Bằng chứng / Ghi chú |
| --- | --- | --- | --- | --- |
| AC-01 | FB-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + local MySQL/Redis (2026-11-18) | Thiếu FB App/Page test và callback HTTPS |
| AC-02 | ZALO-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + local MySQL/Redis (2026-11-18) | Thiếu Zalo OA test và callback HTTPS |
| AC-03 | SEND-01, FB-01, ZALO-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + browser 390px (2026-11-18) | Outbox/FAILED/retry đã kiểm mock; live provider chờ credentials |
| AC-04 – AC-09 | INBOX-01, RT-01 | LOCAL PASS / BROWSER RT NOT RUN | Local MySQL/Redis + Chromium (2026-11-11, 2026-11-16) | Đọc/lọc/trạng thái/tiếp quản pass; transport RT-01 pass TCP; browser 2 tab chưa chạy |
| AC-10 – AC-12b | CUST-01, FB-01, ZALO-01 | LOCAL PASS / LIVE BLOCKED | Local MySQL + Chromium (2026-11-11, 2026-11-18) | Upsert unique, notes reload pass; nhận tin nền tảng thật chờ live |
| AC-13 – AC-14c | PROD-01 | LOCAL BROWSER PASS | Local MySQL/Redis + Chromium (2026-11-14) | CRUD, biến thể, ảnh, soft delete, threshold badge pass |
| AC-15 – AC-21c | CFG-01, AI-01, AI-02 | CODE + UNIT PASS / LIVE BLOCKED | Unit + local settings Chromium (2026-11-18, 2026-12-03) | CFG-01 pass; AI unit tests pass; MySQL pipeline AI chưa chạy và Gemini trả HTTP 403 billing |
| AC-22 – AC-26 | ORDER-01 | LOCAL MYSQL BROWSER PASS | Local MySQL/Redis + Chromium (2026-11-17) | Tạo/sửa/confirm/ship/cancel/snapshot/concurrency pass; phần AI tạo đơn chờ AI live |
| AC-27 | DASH-01 | LOCAL UNIT/SIMULATED PASS / MYSQL RUN BLOCKED | Pytest ASGI + Vitest (2026-12-06) | `vietnam_day_bounds`, Gateway auth, 503, UI cards, filter links, `dashboard:stats:updated` pass; `test_dashboard_integration.py` skipped do Docker dừng |
| AC-28 | RT-01, DASH-01 | LOCAL TRANSPORT + SIMULATED UI PASS | Pytest TCP + Vitest (2026-11-16, 2026-12-06) | Badge nav & Dashboard auto-refresh pass qua `eventConsumer`; browser 2 tab chưa chạy |
| AC-29 – AC-32 | AUTH-01, AUTH-02, DASH-01 | LOCAL BROWSER PASS + UNIT PASS | Chromium MySQL/Redis (2026-11-10) + Vitest `router.test.tsx` (2026-12-06) | Login/refresh/logout/revoke pass; landing `/dashboard` đã nối `DashboardPage` |

## 3. Ma trận ca lỗi và cạnh tranh bắt buộc (`test-plan.md` §3)

| ID | Trạng thái | Phạm vi & Ghi chú |
| --- | --- | --- |
| T-AUTH-01, T-AUTH-02, T-AUTH-03 | PASS (local + simulated) | `test_auth.py` pass (2026-12-06); browser MySQL/Redis pass (2026-11-10); clock tests cho idle 24h |
| T-ORD-01 – T-ORD-05 | PASS (local MySQL 2026-11-17) / SKIPPED hôm nay | Đã chứng minh MySQL row lock ngày 2026-11-17; phiên 2026-12-06 skip integration do Docker dừng |
| T-HOOK-01 – T-HOOK-03 | PASS (simulated local 2026-11-18) / SKIPPED hôm nay | Provider mock HTTP với MySQL/Redis ngày 2026-11-18; live webhook chờ HTTPS |
| T-MSG-01 | PASS (simulated local 2026-11-18) | Outbox retry, delivery unknown, FAILED/retry UI đã kiểm mock |
| T-AI-01 – T-AI-04 | UNIT PASS / MYSQL+LIVE BLOCKED | Logic fence, action idempotency, deadline trong `test_ai_workflow.py` pass; MySQL & Gemini live blocked |
| T-RT-01 | UNIT + TRANSPORT PASS / BROWSER 2 TAB NOT RUN | Unit/TCP + Vitest disconnect/reconnect banner pass (2026-12-06); browser 2 tab chờ Chrome DevTools |
| T-UI-01 | BLOCKED (prototype Chrome) / PARTIAL (React Vitest + 390px trước đó) | Prototype runtime review `BLOCKED` do `DevToolsActivePort`; không gán PASS cho mục chưa chạy |

## 4. Kiểm thử vận hành & NFR (`DEMO-01`)

- **Backup / Restore (`scripts/backup-db.ps1`, `scripts/restore-db.ps1`):** Cú pháp PowerShell đã kiểm; **chưa thực thi dump/restore trên container MySQL 8** do Docker Desktop đang tắt (`BLOCKED`).
- **NFR độ trễ (`60s` / `30s` / `3s`):** **NOT RUN** — chưa đo benchmark browser + live provider; theo `docs/test-plan.md` §4, không dùng kết quả unit/mock thay thế NFR live.

## 5. Bước tiếp theo để đóng hoàn toàn M4

1. Khởi động Docker Desktop, chạy `docker compose -f docker-compose.verify.yml up -d --wait`, rồi chạy `.\.venv\Scripts\python.exe -X utf8 scripts/verify-foundation.py --tb=short -o faulthandler_timeout=30` để xác nhận toàn bộ 10 integration tests (gồm `test_dashboard_integration.py` và `test_ai_workflow.py` trên MySQL 8/Redis 7).
2. Bật `docker compose up -d --wait mysql redis`, chạy migration/seed theo [demo-runbook](demo-runbook.md) và thử thực tế `.\scripts\backup-db.ps1` + `.\scripts\restore-db.ps1`.
3. Mở Chrome với remote debugging (`chrome://inspect/#remote-debugging`) để hoàn tất `UX-01` (`docs/prototype-review.md`) và browser realtime 2 tab (`RT-01` / `DASH-01`).
4. Khi có billing Gemini và App/Page/OA test + URL HTTPS, hoàn tất `EXT-01–03` và nghiệm thu live.
