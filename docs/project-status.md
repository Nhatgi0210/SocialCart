# Trạng thái dự án SocialCart

## Cập nhật kiểm chứng thật M4 + MySQL 8/Redis 7 — 2026-12-07

- **Integration MySQL 8.0.44 / Redis 7.4.7:** `.\.venv\Scripts\python.exe -X utf8 scripts/verify-foundation.py --tb=short -o faulthandler_timeout=30` đạt **74 passed, 0 failed, 0 skipped** (64.14s). Trong quá trình chạy thật đã phát hiện và sửa: lỗi `downgrade()` ở `0008_ai_workflow.py` (MySQL `1553`), lỗi `platform-service` từ chối tin `sender == "AI"` (`MESSAGE_NOT_SENDABLE`), và cách ly test `test_dashboard_integration.py` / `test_inbox_integration.py` / `test_platform_pipeline.py`.
- **Backup / Restore MySQL 8:** đã sửa PowerShell 5.1 UTF-8 BOM/encoding trong `scripts/backup-db.ps1` và `scripts/restore-db.ps1`, chạy thử thành công trên DB cô lập `socialcart_backup_verify` (dump `31962` bytes không BOM, khôi phục đủ `22` bảng và giữ nguyên dữ liệu tiếng Việt).
- **UX-01 (Prototype Chromium):** chạy `.cache/ux01-audit.js` trên Chromium `1254` tại `127.0.0.1:5500`; sửa 4 lỗi nhỏ trong `prototype/` (Enter khi đang loading, `aria-pressed` filter, nút submit modal tạo đơn lần 2, mobile `z-index` + touch target) và chạy lại đạt `issues: []`. Xem [prototype-review](prototype-review.md).
- **M4 Browser E2E 2 tab + Realtime (`DASH-01` + `RT-01` + `AUTH-02`):** chạy `.cache/run-m4-e2e.ps1` trên MySQL 8 / Redis 7 cô lập với Chromium 2 tab: bảo vệ route, login → `/dashboard` khớp DB `Asia/Ho_Chi_Minh`, card filter links, Tab B tiếp quản/tạo đơn cập nhật Dashboard Tab A không F5, `seed-inbox-demo.py --message` tăng badge `Hội thoại` `8 → 9`, ngắt/khôi phục `realtime-service` hiện và tắt cảnh báo, mobile `390x844` không tràn ngang, logout đồng bộ 2 tab.
- **EXT-01 Gemini:** `gemini-3.8-flash` trả HTTP `503` (quá tải); đã đổi `.env` local sang `gemini-3.1-flash-lite` và chạy `check-gemini.py --smoke` đạt **PASS** (`Structured generation: PASS`).
- **Còn BLOCKED (bên ngoài):** `EXT-02` / `EXT-03` (chưa có FB App/Page test, Zalo OA test và callback HTTPS công khai). Chi tiết tại [qa-report](qa-report.md).

## M4 (DASH-01, UX-01, QA-01, DEMO-01) — triển khai & kiểm chứng 2026-12-06

- **DASH-01:** Đã thêm `backend/dashboard-service/app/main.py` (`GET /api/v1/dashboard/stats`, đọc trực tiếp MySQL theo ngày `Asia/Ho_Chi_Minh`), phát sự kiện `dashboard:stats:updated` từ `product-service` qua `RealtimeOutbox`, cập nhật `scripts/start-services.ps1` (`-Milestone M4`) và OpenAPI (`implemented`). Frontend thay shell bằng `DashboardPage.tsx`, nối query filter trên Inbox/Orders/Products và invalidate `['dashboard']` qua Socket.IO.
- **UX-01:** Đã dựng server prototype `127.0.0.1:5500` nhưng phiên `browser` subagent **BLOCKED** do Chrome thiếu `DevToolsActivePort`; trạng thái từng mục trong [prototype-review](prototype-review.md) giữ nguyên **BLOCKED**.
- **DEMO-01:** Đã thêm `scripts/backup-db.ps1`, `scripts/restore-db.ps1`, bỏ qua `backups/` trong `.gitignore`, và viết [demo-runbook](demo-runbook.md). Cú pháp PowerShell pass; chạy dump/restore thực tế trên MySQL 8 đang **BLOCKED** do Docker Desktop dừng.
- **QA-01:** Backend unit/ASGI đạt **64 passed, 10 skipped** (integration MySQL/Redis skip do Docker Desktop engine dừng); frontend `lint`, `typecheck`, **34 passed** (6 files, gồm `DashboardPage.test.tsx`) và `build` (709.69 kB) đều **PASS**. Chi tiết đầy đủ tại [qa-report](qa-report.md).

## AI-01/02 — implementation local 2026-12-03, live BLOCKED

- Đã thêm Gemini structured-output adapter; FAQ lấy câu trả lời nguyên văn từ cấu hình DB;
  durable ai-jobs/actions; flow thu thập thông tin, xác nhận khách, tạo/sửa đơn PENDING,
  timeout context và handoff. Giá/kho được order-service kiểm lại dưới transaction.
- Seller takeover làm tăng generation; conversation/order/delivery kiểm fence và deadline
  trước ghi/gửi. Reply và order có action ID để retry không nhân side effect.
- AI unit tests: **4 passed**; toàn bộ backend suite: **62 passed, 9 skipped**. Test pipeline
  MySQL/Redis: **SKIPPED** do thiếu `SC_TEST_DATABASE_URL`/`SC_TEST_REDIS_URL`. Compile Python
  và Alembic offline SQL đến `0008_ai_workflow` pass; đây chưa phải migration chạy trên MySQL.
- Gemini metadata cho `gemini-3.8-flash` quảng bá `generateContent`; smoke JSON tổng hợp bị
  **HTTP 403** vì Google báo project chưa đủ billing/tier. EXT-01 và trả lời Gemini live
  vì vậy chưa pass. `.env` local có model candidate, `AI_ENABLED=false` vẫn giữ mặc định.
- MySQL local phản hồi nhưng là 9.1.0, ngoài baseline 8.0; user cấu hình không tạo được
  schema cô lập. Redis không nghe ở 6379/16379 và Docker Desktop engine không sẵn; vì vậy
  không chạy integration trên DB ứng dụng. Chưa kiểm browser Inbox, FB/Zalo live hoặc AI live.

Xem lệnh sau migration và cách bật AI có điều kiện trong [setup](setup.md#ai-0102-local).

## CFG-01 và nền tích hợp — local 2026-11-18

- Cài đặt React có CRUD FAQ, ngân hàng và timeout thu thập đơn 1–72 giờ.
  Ai-service lưu cấu hình MySQL và cung cấp API nội bộ đọc FAQ/cấu hình.
- Inbox có gửi và thử lại tin văn bản. Message, takeover và outbox ghi cùng transaction.
  Worker ghi claim bền vững trước provider I/O. Kết quả không xác định chặn retry tự động,
  lỗi chắc chắn chưa mở được kết nối thử tối đa ba lần, provider reject giữ FAILED và nội dung.
- Webhook-service kiểm HMAC Meta và chữ ký Zalo trên raw bytes, ACK sau receipt/job commit.
  Worker qua customer-service và conversation-service để chống trùng và phát RT-01.
  Ở báo cáo ngày 2026-11-18, tin đến chuyển NEEDS_SELLER vì AI worker chưa có. Attachment hiện là dòng mô tả.
- Platform-service có OAuth state dùng một lần gắn phiên seller, PKCE Zalo,
  chọn Page/OA đã cấu hình, mã hóa AES-256-GCM, disconnect và refresh token Zalo.
  Migration mới `0007_platform_delivery`. Cập nhật Gateway và script M3.
- `python -X utf8 scripts/verify-foundation.py --tb=short -o faulthandler_timeout=30`
  đạt **67 pass**, 54,70 giây, với MySQL 8.0.44/Redis 7.4.7 riêng. Test provider dùng
  HTTP mock. Đã kiểm OAuth state/revoke, mã hóa token, thiếu chữ ký, raw bị sửa, DB down,
  receipt trùng, job phục hồi, retry không nhân bubble, claim trước crash và refresh token.
- Chromium qua TCP/MySQL/Redis đã kiểm FAQ tạo/sửa/xóa và reload, bank/timeout persist,
  báo thiếu cấu hình kết nối, gửi/FAILED/thử lại bằng cùng message ID và bố cục 390px.
  Frontend **28 tests**, lint/typecheck/build pass. Vite cảnh báo chunk 705,76 kB.
  Backend có 9 deprecation warnings Uvicorn/websockets như baseline.
  Validator OpenAPI/tài liệu và `git diff --check` pass.

Theo cập nhật ngày 2026-11-18, người dùng chưa có App/Page/OA test hoặc callback HTTPS. **INT-01, FB-01,
ZALO-01 live còn chờ tài khoản/quyền**, gồm đối chiếu link cấp quyền và header Zalo
thật, nhận/gửi tin thật, token refresh thật và thời gian end-to-end. Gemini/key chưa
được kiểm vào thời điểm báo cáo đó; trạng thái hiện tại ở phần AI-01/02 đầu tài liệu.
Xem [hướng dẫn chuẩn bị](platform-integration.md).

## ORDER-01 — local 2026-11-17

- Order-service phục vụ danh sách/lọc, chi tiết, tạo và sửa đơn chờ, cùng các
  bước xác nhận, giao, hoàn thành và hủy. React mở form tạo từ Hội thoại,
  liên kết hai chiều với chi tiết đơn và cập nhật qua RT-01.
- MySQL giữ snapshot tên/giá theo dòng. Sửa số lượng giữ snapshot cũ, biến thể
  thêm lấy giá danh mục hiện tại. Xác nhận/hủy dùng cùng transaction với biến
  động kho, ledger, bản ghi idempotency và outbox. `0006_order_idempotency_response`
  mở rộng cột lưu response cho đơn có nhiều dòng.
- Backend **64 test pass** qua `scripts/verify-foundation.py` với MySQL 8/Redis 7
  riêng. Ca ORDER-01 kiểm hai đơn tranh biến thể cuối, replay đồng thời,
  hoàn kho khi hủy, phiên bản cũ, snapshot sau đổi tên/giá hoặc xóa mềm
  và replay response lớn hơn 64 KiB.
- Chromium đã kiểm tạo từ Inbox, sửa số lượng/ghi chú, cập nhật tab thứ hai,
  xác nhận/giao/hủy, reload và lọc đơn. Ở 390px đã kiểm tạo, xác nhận, giao và hoàn thành.
  Frontend lint, typecheck, **28 test** và build pass. Vite cảnh báo bundle khoảng
  697 kB. Validator tài liệu và `git diff --check` pass.

Luồng do AI tự tạo/sửa và gửi tóm tắt qua nền tảng thuộc các task tích hợp.
Xem [cách chạy demo](setup.md#đơn-hàng-với-dữ-liệu-demo).

## RT-01 — local transport/client 2026-11-16

- Có `realtime-service` Socket.IO :8009, JWT/session auth, guard revoke/expiry và
  fail closed khi Redis lỗi. Guard không giữ phiên idle. Client cleanup khi logout,
  refresh HTTP có giới hạn, dedupe/version/gap và refetch khi reconnect/focus/resync.
- Migration `0005_realtime_outbox` thêm outbox invalidation riêng; PATCH read/status/
  ai-status ghi cùng transaction khi thực sự đổi. MySQL lock dispatcher, Redis retry
  sau 5 giây; sent marker sau publish acceptance. Outbox nền tảng giữ riêng.
- Badge nav lấy tổng hội thoại chưa đọc từ API query `is_read=false`, đã đồng bộ
  OpenAPI. Frontend lint/typecheck/**27 tests**/build pass; Vite warning 635,93 kB.
- Python **3.11.15** trong `.cache/rt-venv` (giữ `.venv` 3.13.3 hiện có), MySQL
  **8.0.44**, Redis **7.4.7** riêng: **63 backend tests PASS, 0 SKIP**. Gồm transaction
  outbox/concurrent dispatcher, Inbox HTTP ASGI → MySQL → Redis → Socket.IO TCP,
  ngắt/phục hồi Pub/Sub và logout/expiry. Xem [bằng chứng](realtime-verification.md).
- **Browser realtime NOT RUN:** browser host/native pipe của phiên này không khả dụng.
  Client DOM/socket mock không thay browser hai tab/mobile. Chưa có producer
  message/order/dashboard hay provider live; không đánh dấu toàn RT/M1/AC-27 hoàn tất.

Task nghiệp vụ tiếp theo đủ phụ thuộc: **ORDER-01**. Kiểm browser RT-01 khi công cụ
trình duyệt hoạt động lại. Validator contract/tài liệu và `git diff --check` pass.
Đã dừng hạ tầng verify, giữ volume/schema độc lập với database ứng dụng.

## PROD-01 — local 2026-11-14

- Product service qua Gateway phục vụ CRUD sản phẩm, biến thể, giá, tồn kho và ảnh.
  Xóa mềm giữ tham chiếu đơn hàng. Xóa biến thể cuối tự chuyển sản phẩm sang ngừng bán.
  Catalog nội bộ mặc định chỉ trả sản phẩm đang bán có biến thể, yêu cầu token nội bộ.
- Migration `0004_product_name_length` mở rộng tên sản phẩm và snapshot tên đơn lên
  200 ký tự. Bộ kiểm chứng `python -X utf8 scripts/verify-foundation.py -o faulthandler_timeout=30`
  đạt **53 pass** trên MySQL 8.0.44 và Redis. Ca catalog kiểm upload hợp lệ và lỗi,
  bộ lọc/phân trang, tranh chấp phiên bản trả 409 và giữ snapshot khi xóa mềm.
- Chromium qua Gateway TCP với DB riêng đã kiểm tạo sản phẩm có ảnh PNG, reload,
  sửa tên, giá và tồn kho, tìm kiếm, nhãn hết hàng, xóa biến thể cuối, thêm biến thể
  và xóa mềm sản phẩm. Đã thử chi tiết ở chiều rộng 390px.
- Frontend lint, typecheck, **21 tests** và build pass. Vite cảnh báo bundle
  584,21 kB trước gzip. Validator OpenAPI/tài liệu và `git diff --check` pass.

Ảnh demo lưu trên filesystem local. Trừ/hoàn tồn khi xác nhận/hủy đơn thuộc ORDER-01.
Việc AI tư vấn bằng catalog thuộc luồng tích hợp AI. Xem [cách chạy demo](setup.md#sản-phẩm-và-tồn-kho-với-dữ-liệu-demo).

## CUST-01 / INBOX-01 — local 2026-11-11

- Hai service phục vụ danh sách/chi tiết khách, ghi chú, hội thoại, tin nhắn, bộ lọc,
  phân trang, đã đọc, trạng thái xử lý và tiếp quản/bật lại AI. Upsert nội bộ cần token
  và giữ một hồ sơ cho mỗi tuple platform/account/user. Schema tiếp tục dùng migration 0003.
- `scripts/seed-inbox-demo.py` tạo 3 khách có nhãn demo, 12 hội thoại và 44 tin nhắn
  trong MySQL local. Seed lặp giữ ghi chú và trạng thái đã chỉnh.
- `python -X utf8 scripts/verify-foundation.py -o faulthandler_timeout=30` đạt **52 pass**.
  Ca mới đi qua Gateway ASGI và MySQL/Redis thật, gồm upsert đồng thời, ghi chú lưu DB,
  GET không đổi đã đọc, PATCH idempotent, phân trang và 409 cho version cũ.
- Chromium qua Gateway TCP với DB test riêng đạt đăng nhập, hồ sơ khách, ghi chú qua reload,
  danh sách và tin nhắn phân trang, lọc, đã đọc, tiếp quản/bật lại AI và đổi trạng thái.
  Kiểm desktop 1440px và mobile web 390px, gồm panel hồ sơ, nút quay về và khôi phục focus.
  Kiểm empty theo bộ lọc và retry sau HTTP 503 do Playwright mô phỏng.
- Frontend lint, typecheck, **21 tests** và build pass. Vite báo chunk 563.43 kB.
  Validator OpenAPI/tài liệu và `git diff --check` pass.

CUST-01 đạt phạm vi local. INBOX-01 đạt đọc/đổi trạng thái local. Tự động tạo hồ sơ từ
tin thật, gửi/retry qua nền tảng, AI worker và socket sẽ kiểm theo các task tích hợp.
Xem [cách chạy demo](setup.md#khách-hàng-và-inbox-với-dữ-liệu-demo).

## AUTH-01 / AUTH-02 — browser local 2026-11-10

Luồng React → Gateway → Auth → MySQL/Redis đã chạy bằng trình duyệt Chromium thật.
Xem [auth-verification](auth-verification.md) để phân biệt browser, ASGI và clock test.

- Dùng lại bốn API AUTH-01. Bổ sung Web Locks cho cookie shared giữa tab,
  BroadcastChannel logout, kiểm `/me` khi focus và dialog xác nhận đăng xuất.
  Không truyền token qua channel/storage; logout gửi Bearer để server blacklist jti hiện tại.
- Sửa runtime pool_pre_ping bằng pin PyMySQL 1.1.1; cả integration auth/foundation
  bật pre-ping để không bỏ lọt lỗi checkout lần hai. Seed đóng pool đúng vòng đời.
- Browser PASS: protected deep link, sai/đúng password, `/me`, reload giữ phiên,
  hai tab refresh đồng thời, hủy/xác nhận logout, hai tab về login, cookie xóa,
  access cũ 401, 401→refresh→retry thành công, Redis down→error→retry phục hồi.
- Browser xác nhận HttpOnly/Lax/Path `/api/v1/auth` và browser storage rỗng;
  Secure=false chỉ cho HTTP dev. Seller local từ MySQL; credentials trong `.env` ignored.
- Backend: **51 PASS, 0 SKIP**, 23.83s qua verify-foundation trên MySQL8/Redis7 thật,
  có login/me/rotation/logout/revoke, seed và health. Frontend **21 tests PASS**,
  lint/typecheck/build PASS; bundle warning 511.77 kB. Validator tài liệu và diff check PASS.

Core auth web/M0 đã có bằng chứng local xuyên suốt; chưa nghiệm thu Dashboard nghiệp vụ,
provider hoặc native. AUTH-02 logout/disconnect socket còn phụ thuộc RT-01 chưa triển khai.
Không gộp trạng thái này thành DONE toàn sản phẩm hay AC-29 Dashboard đầy đủ.

## BOOT-01 / DATA-01 — kiểm chứng 2026-11-10

Kết quả mới nhất cho nền tảng local; các báo cáo phía dưới giữ bằng chứng lịch sử.
Python **3.11.18**, Node **24.14.0**, npm **11.9.0**, MySQL **8.0.44**, Redis **7.4.7**.
Đã tạo `.venv` 3.11, khóa dependencies Windows và image digest; tách Compose kiểm thử
13306/16379 với Compose ứng dụng 3306/6379. Wamp đang dừng, dữ liệu Wamp không sửa/xóa.

- `.venv/Scripts/python.exe -X utf8 scripts/verify-foundation.py -o faulthandler_timeout=30`:
  **51 PASS, 0 SKIP**, 26.33s. MySQL/Redis thật: auth integration, migration rỗng,
  nâng cấp user/FAQ cũ, backfill/downgrade/upgrade, seed seller/catalog lặp, giữ hash/password,
  17 bảng ứng dụng InnoDB, UTC, unique/FK/check và health 200/503. HTTP integration qua ASGI.
- Node 24.14.0: `npm ci --no-audit`, lint, typecheck, **16 frontend tests**, build PASS;
  bundle warning 503.66 kB như trước. Không chạy audit hay visual/browser E2E trong task này.
- Compose ứng dụng healthy; `alembic upgrade head` thật tới **0003_contract_fields**.
  Start M0 bằng script, GET qua TCP 8000/8001 đều **200**; sau đó đã dừng hai service.
- MySQL8 Docker `socialcart_db` mới chưa seed người bán/catalog; fixture seed chỉ trong DB test.
  Keys đã tạo local, không commit. MySQL/Redis ứng dụng vẫn chạy; hạ tầng test đã stop
  để giảm tài nguyên, không xóa schema/volume.
- `validate-docs.py`, SQL offline đến head và `git diff --check`: **PASS**.
- Sửa lỗi Settings: literal duration đọc được chuỗi `.env` nhưng vẫn từ chối giá trị trái baseline.
- Bổ sung migration `0003` và model theo contract: message error/delivery_unknown,
  variant threshold, FAQ keywords/question length, ai_context, tổng đơn >0,
  FK đảm bảo đơn/hội thoại cùng customer. Không đổi HTTP contract và không sửa migration cũ.

BOOT-01 và baseline schema DATA-01 đã có kiểm chứng local theo phạm vi trên.
Các transaction tồn kho/concurrency, outbox/AI workflow vẫn thuộc task nghiệp vụ tương ứng.
**M0 chưa hoàn tất** vì chưa kiểm browser auth E2E; AUTH-02/logout nhiều tab/socket còn việc.
Chi tiết nguồn, giới hạn, cách chạy lại và commit: [foundation-verification](foundation-verification.md).

Ngày kiểm tra: **2026-11-09, Asia/Saigon**. AUTH-01 bắt đầu trên `8b8ce99`, sau đó đồng bộ hai commit GitHub tới `eeff99a` trước bàn giao. Giữ migration/name và kế hoạch React Native đã có trên remote; không thêm migration trùng. Báo cáo phân biệt code với hành vi đã được kiểm chứng; không thay nghiệm thu của người dùng. Bằng chứng 2026-11-05/2026-10-30 được giữ bên dưới.

## Bổ sung React Native 2026-11-05 — DOCUMENTATION ONLY

Người dùng yêu cầu React Native cho môn đa nền tảng và chọn chỉ cập nhật tài liệu.
D-15 đưa mobile vào phạm vi, dùng chung backend/MySQL với web. Có [mobile-plan](mobile-plan.md)
và backlog MOB-00–05; đồng bộ PRD/Feature Spec/TDD/data-rules/setup/test plan.
Expo/Android là đề xuất chưa chốt; auth native cần contract riêng trước code.
Chưa có `mobile/`, dependency, build, test native hoặc API native. M0 chưa hoàn tất.

## Cập nhật kiểm chứng local 2026-11-05

- Sửa start/stop PowerShell: truyền PYTHONPATH thực, quote đường dẫn có khoảng trắng,
  tách stderr/stdout, đặt working directory, bỏ reload khỏi tiến trình nền và tránh biến `$PID` chỉ đọc.
- Smoke tests nạp từng service bằng module riêng và gọi HTTP health với bốn tổ hợp DB/Redis.
- Migration `0001` bỏ DROP TYPE không hợp lệ trên MySQL; chỉ định InnoDB và DATETIME(6).
  Cấu hình Alembic đọc được trên Windows locale. Migration `0002_user_name` bổ sung
  users.name, backfill dữ liệu cũ; model/seed đọc SEED_SELLER_NAME. HTTP contract không đổi.
- Tạo `socialcart_db` trên Wamp MySQL 9.1.0 tại 127.0.0.1:3306 và tài khoản ứng dụng
  chỉ có quyền trên schema này; credential nằm trong `.env` bị Git ignore.
  Có 17 bảng ứng dụng InnoDB + alembic_version, revision `0002_user_name`. Chưa seed người bán/catalog.
- Tạo `.venv` bằng Python 3.12.5, cài backend/requirements-dev.txt và scripts/requirements-docs.txt.
  Chưa xác minh Python 3.11/MySQL 8, Redis hay auth thật; M0 vẫn chưa hoàn tất.
- `pytest backend/tests -q -p no:cacheprovider`: **17 PASS** khi đặt
  SOCIALCART_MIGRATION_TEST_URL trỏ database thử mới, rỗng, hậu tố `_migration_test`.
  Có upgrade 0001 → insert user fixture → upgrade head/backfill → downgrade base → upgrade head.
  Test không dùng DATABASE_URL ứng dụng; mặc định bỏ qua integration nếu thiếu URL test.
- `scripts/validate-docs.py`: PASS (45 operations, 61 schemas, 129 examples, 43 ACs).
- Start M0 thật thành công; HTTP health cả hai port trả **503 với db=ok, redis=error**.
  Stop script dừng cả hai; không còn listener 8000/8001. Chưa có bằng chứng Redis khỏe thật.
- `git diff --check`: PASS. Frontend/browser/provider không chạy trong lượt này.

## Hiện trạng theo task

| Task | Trạng thái | Bằng chứng / phần còn thiếu |
| --- | --- | --- |
| DOC-01 | Có baseline | PRD, Feature Spec, data rules, contracts, kế hoạch và validator đã có |
| BOOT-01 | LOCAL BASELINE PASS (2026-11-10) | Python 3.11.18/MySQL 8.0.44/Redis 7.4.7, lock/digest, migration/seed/health thật; xem cập nhật mới nhất |
| BOOT-02 | LOCAL CHECKS PASS / VISUAL NOT RUN | React 18/TypeScript/Vite/MUI 5; theme Concept B; router, Axios/Query/Zustand, memory token, refresh single-flight và loading/error/retry. Cài từ lockfile, lint/typecheck/16 tests/build pass; chưa nghiệm thu visual |
| AUTH-01 | LOCAL MYSQL/REDIS INTEGRATION PASS (2026-11-10) | HTTP ASGI với MySQL/Redis thật; chưa browser E2E |
| AUTH-02 | CORE WEB BROWSER PASS (2026-11-10) | Chromium + MySQL/Redis thật; logout nhiều tab/refresh/revoke/recovery pass; socket disconnect chờ RT-01, Dashboard shell |
| DATA-01 | LOCAL SCHEMA CHECKS PASS (2026-11-10) | Migration 0003, backfill/rollback/seed/constraints thật; transaction kho và workflow nghiệm thu trong task nghiệp vụ |
| CUST-01 | LOCAL PASS | API, hồ sơ/ghi chú và upsert nội bộ đã kiểm với MySQL |
| INBOX-01 | LOCAL READ/STATE PASS | Inbox, lịch sử, lọc/phân trang, đọc và tiếp quản. Facebook/Zalo live và kiểm browser realtime còn chờ |
| PROD-01 | LOCAL BROWSER PASS (2026-11-14) | CRUD catalog/ảnh/tồn kho qua Chromium và MySQL/Redis; xem báo cáo đầu trang |
| RT-01 | LOCAL TRANSPORT/CLIENT PASS (2026-11-16) / BROWSER NOT RUN | Outbox, TCP Socket.IO, auth/revoke, Pub/Sub recovery và client mock; xem realtime-verification |
| ORDER-01 | LOCAL MYSQL PASS (2026-11-17) | Lifecycle và transaction kho người bán; AI-02 tạo/sửa PENDING mới có code, pipeline DB test chưa chạy |
| AI-01/02 | LOCAL PIPELINE + GEMINI SMOKE PASS / PLATFORM LIVE BLOCKED | Pipeline MySQL 8/Redis 7 pass (`74 passed, 0 skipped` sau sửa `0008` downgrade & `AI` sender); `gemini-3.1-flash-lite` smoke PASS; FB/Zalo live chờ `EXT-02/03` |
| DASH-01 | LOCAL MYSQL BROWSER PASS (2026-12-07) | `test_dashboard_integration.py` trên MySQL 8 + Chromium 2 tab E2E pass (realtime update, filter links, `390px`) |
| UX-01 | RUNTIME CHROMIUM PASS / CHỜ USER DUYỆT (2026-12-07) | Đã kiểm 10 mục trên Chromium `1254` (`issues: []` sau 4 bản vá nhỏ); xem [prototype-review](prototype-review.md) |
| QA-01 | LOCAL + MYSQL8 + BROWSER E2E PASS / FB-ZALO LIVE BLOCKED (2026-12-07) | Xem [qa-report](qa-report.md); 74 backend pass (0 skip), 34 frontend pass, M4 2-tab E2E pass; còn thiếu `EXT-02/03` |
| DEMO-01 | VERIFIED ON ISOLATED MYSQL 8 (2026-12-07) | Đã có [demo-runbook](demo-runbook.md) và kiểm thực tế `backup-db.ps1` / `restore-db.ps1` trên MySQL 8.0.44 |

**M0 chưa hoàn tất.** Chưa có bằng chứng auth với MySQL/Redis thật hoặc provider live; bằng chứng migration MySQL 9.1 trước đó không thay kiểm baseline MySQL 8.

## AUTH-01 — bằng chứng ngày 2026-11-09

- `backend/auth-service/app/main.py`: bốn endpoint auth; access 900s; refresh cookie HttpOnly/Lax, Path `/api/v1/auth`, Secure theo cấu hình; kiểm Origin bắt buộc; lỗi sai email/password/inactive giống nhau; không trả refresh trong JSON; response không cache.
- `backend/shared/auth.py`: verify RS256 với đầy đủ claims; Redis lưu SHA-256 refresh, rotation nguyên tử bằng Lua, session tối đa 7 ngày và idle 24h; hoạt động đã xác thực cập nhật idle. Logout xóa sid, blacklist jti hiện tại khi có access hợp lệ; mọi access của sid bị chặn. Socket disconnect còn phụ thuộc RT-01.
- Gateway kiểm phiên trước khi proxy API được bảo vệ, Redis lỗi trả 503; chặn route ngoài map và prefix giả; bỏ header identity giả; giữ raw webhook bytes/signature và nhiều Set-Cookie. Chưa triển khai provider webhook.
- Dùng nguyên migration `0002_user_name` và model/name từ commit remote; không thay schema/migration trong AUTH-01. Seed giữ `SEED_SELLER_NAME` mặc định `Seller`, dùng Argon2id, không trim password và không thay password đã tồn tại. Login tương thích hash bcrypt cũ.
- Dependency auth khóa PyJWT 2.14.0, cryptography 50.0.2, argon2-cffi 25.1.0, bcrypt 5.0.0, email-validator 2.3.0; test fakeredis[lua] 2.32.1. Tham khảo [PyJWT RS256/claims](https://pyjwt.readthedocs.io/en/latest/usage.html), [Argon2 API](https://argon2-cffi.readthedocs.io/en/stable/howto.html), [Redis Lua atomicity](https://redis.io/docs/latest/develop/programmability/eval-intro/). Chưa audit toàn bộ dependency backend.

| Lệnh | Kết quả / giới hạn |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest backend/tests -q -p no:cacheprovider` | 47 PASS, 2 SKIP (thiếu URLs cho integration auth/migration); Python 3.13.3, RSA thật, Lua trong fakeredis, DB mock. Có health hai service độc lập, login/me/refresh/logout qua Gateway, concurrent refresh, replay, idle/max age, revoke/blacklist, Origin/CORS, DB/Redis lỗi, seed idempotency và SQL offline |
| `.\.venv\Scripts\python.exe -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head --sql` | PASS — sinh SQL tới `0002`; **không thực thi lên MySQL**. INI comments đổi ASCII để đọc được trên Windows; `-X utf8` cần cho SQL Unicode khi redirect |
| `npm.cmd --prefix frontend run lint`, `run typecheck`, `run test -- --run`, `run build` | PASS — 16 tests; build còn warning bundle 503.66 kB. Không đổi frontend, không chạy npm ci lại |
| `docker version`, `py -0p` | BLOCKED — daemon không có pipe docker_engine; launcher không phát hiện Python 3.11; venv hiện tại Python 3.13.3 |

Test integration mới ở `backend/tests/test_auth_integration.py`, chỉ chạy khi có MySQL database `socialcart_test_*` và Redis DB 15 được dành riêng. Tự upgrade Alembic, tạo seller riêng, kiểm auth/rotation/revoke qua Gateway ASGI; không phải browser E2E. Không DROP/FLUSHDB; chỉ xóa seller/session của test. Hướng dẫn ở [setup](setup.md). Lượt này không chạy integration/migration online; Docker image patch/digest và visual QA còn thiếu.

## Phạm vi thay đổi BOOT-02 (lịch sử 2026-10-30)

- `frontend/`: manifest/lockfile, cấu hình Vite/TypeScript/ESLint/Vitest; `src/components`, `pages`, `services`, `stores`, `theme`, `types` và tests.
- `.node-version`: Node 24.14.0; `.gitignore`: bỏ qua npm cache local.
- README, AGENTS, setup, implementation plan, technical design, test plan và skill local setup được sửa để không còn báo sai rằng chưa có scaffold.
- Không đổi HTTP contract, schema hay migration. API client dùng đúng OpenAPI đã có; tất cả HTTP qua Gateway `/api/v1`, cookie credentials, access token chỉ trong memory.
- Login về `/dashboard` nhưng chỉ hiển thị shell/người bán và trang chờ. Không coi đây là Dashboard nghiệm thu AC-29. Lỗi logout giữ phiên hiện tại và cho thử lại vì server chưa xác nhận revoke.

## Môi trường và giới hạn BOOT-02 (lịch sử 2026-10-30)

Windows/PowerShell; Python global và `.venv` đều **3.13.3**, chưa có Python 3.11 được launcher phát hiện. Node **24.14.0**, npm **11.9.0**. Docker CLI có mặt nhưng daemon không kết nối được qua `docker_engine`; chưa chạy Compose, migration hoặc seed. Không đọc hay sử dụng credential nền tảng.

Frontend giữ React 18/MUI 5 theo baseline. Vite 7 và Node 24 được khóa; yêu cầu Node được đối chiếu với [Vite guide](https://vite.dev/guide/), peer dependency React/Emotion theo [MUI 5 installation](https://v5.mui.com/material-ui/getting-started/installation/). Phiên bản dependency exact ở `frontend/package.json`, dependency gián tiếp ở lockfile.

## Lệnh và kết quả BOOT-02 (lịch sử 2026-10-30)

Các test HTTP mô phỏng không chứng minh auth backend hoạt động. Lệnh chạy từ root, dùng virtualenv hiện có; không chạy cleanup vào DB người dùng.

| Lệnh / kiểm tra | Kết quả | Phạm vi |
| --- | --- | --- |
| `npm.cmd --prefix frontend ci --offline --cache .cache/npm --no-audit` | PASS — cài sạch 332 packages từ lockfile/cache, đầy đủ install scripts | Node 24.14.0/npm 11.9.0; cache được tạo bằng online install trước đó. Audit online chạy riêng |
| `npm.cmd --prefix frontend run lint` | PASS — không lỗi/cảnh báo ESLint | Source/config frontend |
| `npm.cmd --prefix frontend run typecheck` | PASS | TypeScript strict |
| `npm.cmd --prefix frontend run test -- --run` | PASS — 16 tests, 2 files | HTTP mô phỏng + jsdom: protected deep links, bootstrap loading/401/503/retry, login validation/lỗi/duplicate submit, shell/logout, refresh single-flight/retry hữu hạn và refresh đến muộn sau logout |
| `npm.cmd --prefix frontend run build` | PASS, có warning chunk lớn | JS khoảng 503.66 kB (gzip 164.66 kB); cần chia bundle khi mở rộng chức năng. Chưa đo NFR tải trang trong browser |
| `.\.venv\Scripts\python.exe -m pytest backend/tests -q -p no:cacheprovider` | PASS — 10 tests | Smoke/import trên Python 3.13.3; không có MySQL/Redis thật |
| `.\.venv\Scripts\python.exe scripts/validate-docs.py` | PASS — 45 operations, 61 schemas, 129 examples, 43 ACs truy vết | Static only; cài `scripts/requirements-docs.txt` vào `.venv` trước khi chạy |
| `docker version` | BLOCKED — daemon không chạy/kết nối được | Chưa kiểm Compose/migration/seed |
| Browser visual QA | NOT RUN | Browser access host unavailable; fallback Chrome bị Computer Use dừng vì không xác định URL đủ chắc chắn. Không có screenshot, không xác nhận desktop/mobile/keyboard/reduced-motion |
| `git diff --check` | PASS | Không có lỗi whitespace; Git chỉ nhắc chuyển LF/CRLF ở một số file đã có |
| `npm.cmd --prefix frontend audit --json --cache .cache/npm --fetch-retries=0 --fetch-timeout=10000` | 2 moderate, 0 high/critical | Audit online sau cập nhật Vitest; chi tiết và giới hạn bên dưới |

### Dependency audit

Đã thay Vitest ban đầu bằng **5.0.5**, peer-compatible với Vite 7/Node 24; loại bỏ cảnh báo critical từ bộ test. Online install sau cập nhật còn **2 moderate** trong `react-router`/`react-router-dom` 6.30.6; không có high/critical. Không coi kết quả “0 vulnerabilities” của cài offline là audit online.

Hai advisory của upstream là [redirect từ untrusted path](https://github.com/remix-run/react-router/security/advisories/GHSA-wrjc-x8rr-h8h6) và [SSR hydration deserializeErrors](https://github.com/remix-run/react-router/security/advisories/GHSA-337j-9hxr-rhxg). Shell hiện dùng các đích navigation hằng số, không dùng return URL từ query và không có SSR/hydration. Đây là giới hạn phạm vi hiện tại, không phải tuyên bố thư viện đã an toàn. npm đề xuất Router 7 để vá; baseline yêu cầu Router 6 nên chưa tự nâng major. Cần xử lý quyết định này trước khi release hoặc thêm redirect động/SSR.

## Bước tiếp theo

1. AUTH-02: kiểm browser UI→Gateway→auth→MySQL/Redis, refresh/logout/revoke; M0 chưa hoàn tất.
2. PROD-01 tiếp theo phần Inbox local. Chuẩn bị RT-01 và SEND-01 theo phụ thuộc.
3. ORDER-01 kiểm transaction kho/concurrency; RT-01 kiểm socket/reconnect/logout.
4. React Native theo MOB-01/MOB-02 sau khi chốt Expo/CLI và nền tảng; không suy auth browser thành native.
