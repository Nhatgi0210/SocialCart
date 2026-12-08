# Báo cáo kiểm thử và nghiệm thu M4 (QA-01)

- **Ngày kiểm tra:** `2026-12-07` (`Asia/Ho_Chi_Minh`) — cập nhật bổ sung từ lượt `2026-12-06`
- **Commit nền:** `7dfd730` + các bản vá tích hợp MySQL 8, UX-01 prototype và báo cáo ngày `2026-12-07`
- **Môi trường:** Windows, Python `3.11.18` (`.venv`), Node `24.14.0`, npm `11.9.0`, MySQL `8.0.44` (Docker `socialcart-mysql-1`), Redis `7.4.7` (Docker `socialcart-redis-1`), Chromium `1254` (`playwright-core`)
- **Phạm vi còn BLOCKED:** Tài khoản test Facebook Page, Zalo OA và callback HTTPS công khai (`EXT-02`, `EXT-03`) chưa được cung cấp → phần live Messenger / Zalo OA vẫn **BLOCKED**.

## 1. Kết quả kiểm tra tự động trong phiên `2026-12-06` – `2026-12-07`

| Lệnh / Kiểm tra | Kết quả | Phạm vi |
| --- | --- | --- |
| `.\.venv\Scripts\python.exe -X utf8 scripts/verify-foundation.py --tb=short -o faulthandler_timeout=30` | **74 passed, 0 failed, 0 skipped** (64.14s) | Toàn bộ backend test trên MySQL `8.0.44` + Redis `7.4.7` thật (gồm `test_dashboard_integration.py`, `test_orders_integration.py`, `test_platform_pipeline.py`, `test_realtime_integration.py`, `test_migrations.py`) |
| Backup & Restore trên `socialcart_backup_verify` (`backup-db.ps1` / `restore-db.ps1`) | **PASS** | Dump `31962` bytes (`NO_UTF8_BOM=True`), xóa dữ liệu thử, restore lại đủ `22` bảng và giữ nguyên chuỗi tiếng Việt |
| `node .cache/ux01-audit.js` trên prototype `127.0.0.1:5500` | **PASS** (`issues: []`) | Chromium `1254` kiểm đủ 10 mục `docs/prototype-review.md` sau khi sửa 4 lỗi nhỏ |
| `powershell -NoProfile -ExecutionPolicy Bypass -File .cache\run-m4-e2e.ps1` (`m4-browser-e2e.js`) | **PASS** | Chromium 2 tab trên MySQL 8/Redis 7 cô lập: redirect `/orders` → `/login`, login → `/dashboard` (khớp số liệu DB), card filter links, cập nhật Dashboard 2 tab không F5, unread badge realtime (`8 → 9`), ngắt/phục hồi `realtime-service`, mobile `390x844` không tràn ngang, logout 2 tab |
| `.\.venv\Scripts\python.exe -X utf8 scripts/check-gemini.py --smoke` (`gemini-3.1-flash-lite`) | **PASS** | Metadata + structured JSON smoke `{"ok": true}` đạt HTTP `200` (EXT-01 pass cho model `gemini-3.1-flash-lite`; chưa đo live chat qua FB/Zalo) |
| `npm.cmd --prefix frontend run lint`, `run typecheck`, `run test -- --run`, `run build` | **PASS** (2026-12-06) | ESLint, `tsc --noEmit`, **34 passed** (6 files), build `709.69 kB` |
| `.\.venv\Scripts\python.exe -X utf8 scripts/check-integrations.py` | **BLOCKED (FB/Zalo)** | `Shared: configured`, `Gemini: configured`, `ENCRYPTION_KEY: True`; thiếu `FB_*`, `ZALO_*`, `PUBLIC_API_URL` HTTPS |

## 2. Lỗi phát hiện và đã sửa khi chạy kiểm chứng thật (`2026-12-07`)

1. **`backend/shared/db/migrations/versions/0008_ai_workflow.py`:** `downgrade()` gọi `op.drop_index("ix_ai_job_conversation")` trước `op.drop_table("ai_jobs")` gây lỗi MySQL `1553` (index đang gắn khóa ngoại). Đã sửa bằng cách drop bảng `ai_jobs` và `ai_actions` trực tiếp giống `0001_initial_schema.py`; `test_mysql_upgrade_backfill_downgrade` đã **PASS**.
2. **`backend/platform-service/app/main.py`:** `dispatch_message()` kiểm tra `row.sender != "SELLER"`, từ chối tin AI (`sender == "AI"`) bằng `MESSAGE_NOT_SENDABLE`. Đã sửa thành `row.sender not in ("SELLER", "AI")`; toàn bộ pipeline AI + outbox trong `test_platform_pipeline.py` đã **PASS**.
3. **Cách ly test tích hợp (`test_dashboard.py`, `test_dashboard_integration.py`, `test_inbox_integration.py`, `test_platform_pipeline.py`):** thêm `fresh=True` khi nạp service sau mock Redis, dọn dữ liệu sau test Dashboard, và lọc `Order.conversation_id == conv_id` trong `test_platform_pipeline.py`.
4. **Windows PowerShell 5.1 encoding trong `scripts/backup-db.ps1` và `scripts/restore-db.ps1`:** đổi sang ghi UTF-8 không BOM và pipe `$OutputEncoding` UTF-8 không BOM để `mysql` CLI không lỗi cú pháp và không hỏng dấu tiếng Việt.
5. **Prototype `UX-01` (`prototype/app.js`, `prototype/styles.css`):** sửa 4 lỗi từ audit Chromium (submit trùng bằng Enter khi đang loading, `aria-pressed` ở filter, nút submit modal tạo đơn bị disable lần 2, `.sidebar` che `#btn-back` và touch target mobile).

## 3. Ma trận truy vết PRD (AC-01 – AC-32)

Các mục chạy qua mock provider HTTP vẫn ghi rõ **simulated**, không gộp thành **live**.

| AC | Task | Trạng thái | Loại kiểm chứng | Bằng chứng / Ghi chú |
| --- | --- | --- | --- | --- |
| AC-01 | FB-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + MySQL 8/Redis 7 (2026-12-07) | Thiếu FB App/Page test và callback HTTPS (`EXT-02`) |
| AC-02 | ZALO-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + MySQL 8/Redis 7 (2026-12-07) | Thiếu Zalo OA test và callback HTTPS (`EXT-03`) |
| AC-03 | SEND-01, FB-01, ZALO-01 | LOCAL SIMULATED PASS / LIVE BLOCKED | Simulated + MySQL 8/Redis 7 (2026-12-07) | Outbox/FAILED/retry kiểm với provider mock; live chờ credentials |
| AC-04 – AC-09 | INBOX-01, RT-01 | LOCAL PASS | MySQL 8/Redis 7 + Chromium 2 tab (2026-12-07) | Đọc/lọc/trạng thái/tiếp quản + realtime 2 tab + ngắt kết nối pass |
| AC-10 – AC-12b | CUST-01, FB-01, ZALO-01 | LOCAL PASS / LIVE BLOCKED | MySQL 8 + Chromium (2026-11-11, 2026-12-07) | Upsert unique, notes reload pass; nhận tin nền tảng thật chờ live |
| AC-13 – AC-14c | PROD-01 | LOCAL BROWSER PASS | MySQL 8/Redis 7 + Chromium (2026-11-14, 2026-12-07) | CRUD, biến thể, ảnh, soft delete, threshold badge pass |
| AC-15 – AC-21c | CFG-01, AI-01, AI-02 | LOCAL PIPELINE + GEMINI SMOKE PASS / PLATFORM LIVE BLOCKED | MySQL 8/Redis 7 + `check-gemini.py --smoke` (2026-12-07) | Pipeline AI/order/takeover trên MySQL 8 pass (`test_platform_pipeline.py`); Gemini `gemini-3.1-flash-lite` structured JSON smoke **PASS**; end-to-end qua FB/Zalo live chờ `EXT-02/03` |
| AC-22 – AC-26 | ORDER-01 | LOCAL MYSQL BROWSER PASS | MySQL 8/Redis 7 + Chromium (2026-11-17, 2026-12-07) | Tạo/sửa/confirm/ship/cancel/snapshot/concurrency pass |
| AC-27 | DASH-01 | LOCAL MYSQL BROWSER PASS | MySQL 8/Redis 7 + Chromium 2 tab (2026-12-07) | API thật theo `Asia/Ho_Chi_Minh`, card filter links, auto-refresh 2 tab không F5 pass |
| AC-28 | RT-01, DASH-01 | LOCAL BROWSER PASS | MySQL 8/Redis 7 + Chromium 2 tab (2026-12-07) | Badge nav `8 → 9` từ `seed-inbox-demo.py --message` và disconnect/recovery pass |
| AC-29 – AC-32 | AUTH-01, AUTH-02, DASH-01 | LOCAL BROWSER PASS | MySQL 8/Redis 7 + Chromium 2 tab (2026-12-07) | Protected redirect, wrong pass, login → `/dashboard`, logout 2 tab đồng bộ về `/login` pass |

## 4. Ma trận ca lỗi và cạnh tranh bắt buộc (`test-plan.md` §3)

| ID | Trạng thái | Phạm vi & Ghi chú |
| --- | --- | --- |
| T-AUTH-01 – T-AUTH-03 | PASS | `test_auth.py` + `test_auth_integration.py` (MySQL 8/Redis 7) + Chromium 2 tab (2026-12-07) |
| T-ORD-01 – T-ORD-05 | PASS | `test_orders_integration.py` trên MySQL 8.0.44 thật (`74 passed, 0 skipped` ngày 2026-12-07) |
| T-HOOK-01 – T-HOOK-03 | PASS (simulated provider) | `test_platform_pipeline.py` trên MySQL 8/Redis 7 thật (2026-12-07); live webhook chờ HTTPS |
| T-MSG-01 | PASS (simulated provider) | `test_platform_pipeline.py` + `test_provider_adapters.py` (2026-12-07) |
| T-AI-01 – T-AI-04 | PASS (simulated decision + unit + Gemini smoke) | `test_ai_workflow.py` + `test_platform_pipeline.py` MySQL 8 + `gemini-3.1-flash-lite` smoke (2026-12-07) |
| T-RT-01 | PASS | `test_realtime_integration.py` + Chromium 2 tab disconnect/recovery `m4-browser-e2e.js` (2026-12-07) |
| T-UI-01 | PASS (prototype Chromium + React 390px) | Prototype UX-01 (`issues: []`) + React `/dashboard` `390x844` + `AppShell`/`DashboardPage` tests; chờ người dùng duyệt cuối |

## 5. Kiểm thử vận hành & NFR (`DEMO-01`)

- **Backup / Restore (`scripts/backup-db.ps1`, `scripts/restore-db.ps1`):** **PASS** trên `socialcart_backup_verify` (MySQL `8.0.44`).
- **NFR độ trễ (`60s` / `30s` / `3s`):** NFR live với provider thật **NOT RUN** do thiếu tài khoản test Facebook Page / Zalo OA và callback HTTPS công khai (`EXT-02`, `EXT-03`).

## 6. Bước còn lại phía hạ tầng ngoài (External)

1. Cung cấp Meta App / Page test (`FB_*`) và/hoặc Zalo OA test (`ZALO_*`) + tunnel HTTPS (`ngrok http 8000` → `PUBLIC_API_URL`) theo [platform-integration](platform-integration.md) để nghiệm thu live OAuth, webhook và gửi/nhận tin thật (`EXT-02`, `EXT-03`).
2. Người dùng review và xác nhận chấp nhận prototype / design brief sau các sửa lỗi `UX-01`.
