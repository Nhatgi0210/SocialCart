# Kế hoạch triển khai MVP

Cập nhật **2026-12-07 (M4 & MySQL 8/Browser E2E):** đã chạy kiểm chứng toàn bộ trên MySQL 8.0.44 + Redis 7.4.7 (**74 backend tests pass, 0 skip**), thực nghiệm thành công `backup-db.ps1` / `restore-db.ps1`, chạy runtime `UX-01` trên Chromium (`issues: []` sau 4 bản vá), pass E2E M4 2 tab + disconnect/recovery + `390x844`, và pass smoke Gemini `gemini-3.1-flash-lite` (`EXT-01`). Chỉ còn phần live Facebook Page / Zalo OA (`EXT-02/03`) chờ tài khoản test và callback HTTPS. Chi tiết ở [qa-report](qa-report.md) và [project-status](project-status.md).

CFG-01 có cấu hình và UI đã kiểm local ngày 2026-11-18. SEND-01 có luồng bền vững
và kiểm thử provider mô phỏng. INT-01, FB-01 và ZALO-01 có adapter/OAuth/webhook,
còn kiểm live sau khi có App/Page/OA test và URL HTTPS. Xem
[chuẩn bị tích hợp](platform-integration.md) và [bằng chứng](project-status.md).

PROD-01 đã kiểm qua Chromium và MySQL/Redis local ngày 2026-11-14.
CUST-01 và phạm vi đọc/đổi trạng thái INBOX-01 đã kiểm local ngày 2026-11-11.
RT-01 đã triển khai core outbox/Socket.IO và client ngày 2026-11-16; kiểm chứng
transport MySQL/Redis thật và test client ở [realtime-verification](realtime-verification.md).
Browser runtime chưa chạy do browser host không khả dụng; chưa đóng toàn M1/AC-28.
ORDER-01 đã kiểm luồng người bán và transaction tồn kho local ngày 2026-11-17.
SEND-01, webhook và AI worker tiếp tục hoàn thiện hành vi gửi/nhận và tự động trả lời.
Xem [bằng chứng](project-status.md).

Auth cập nhật 2026-11-10: AUTH-01 và core AUTH-02 có bằng chứng browser local
UI→Gateway→Auth→MySQL/Redis, gồm refresh/logout nhiều tab và revoke. Xem
[auth-verification](auth-verification.md). Socket disconnect có transport evidence RT-01;
Dashboard vẫn shell.

Cập nhật nền tảng 2026-11-10: đã chuẩn hóa môi trường và bổ sung bộ kiểm chứng thật
BOOT-01/DATA-01 trên MySQL 8/Redis 7; xem [foundation-verification](foundation-verification.md)
và [project-status](project-status.md). Schema mới nối tiếp AUTH-01 bằng migration `0003`.
Đây là nghiệm thu nền tảng local; M0 còn browser/auth E2E, các task nghiệp vụ vẫn riêng.

Cập nhật **2026-11-09**. DOC-01 có baseline; BOOT-01 còn kiểm chứng Python 3.11/MySQL/Redis; BOOT-02 có frontend và kiểm tra local. AUTH-01 đã triển khai và kiểm HTTP mô phỏng/fakeredis, chưa chạy integration thật; AUTH-02 chưa kiểm end-to-end bằng browser. Chi tiết lệnh/kết quả/giới hạn ở [trạng thái dự án](project-status.md). M0 chưa hoàn tất. Thứ tự là phụ thuộc kỹ thuật, không phải cam kết thời gian. FR/AC tham chiếu [PRD](product-requirements.md); quy tắc chung ở [AGENTS](../AGENTS.md).

## Các mốc bàn giao

| Mốc | Đầu ra quan sát được | Điều kiện bắt đầu |
| --- | --- | --- |
| M0 — nền tảng + auth | DB migration được, login/me/refresh/logout hoạt động từ UI qua Gateway | Không cần tài khoản nền tảng/AI |
| M1 — inbox + catalog | Xem khách/hội thoại/tin nhắn từ DB; quản lý sản phẩm, tiếp quản AI, realtime | M0; fixture local có nhãn |
| M2 — đơn hàng | Tạo/sửa/xác nhận/hủy đơn, snapshot giá, transaction kho | M1 |
| M3 — nền tảng + AI | Nhận/gửi tin Facebook và Zalo OA; FAQ, thu thập đơn, handoff | M2 và EXT-01–03 |
| M4 — demo nghiệm thu | Dashboard, UX, recovery và báo cáo bằng chứng | M3; test plan hoàn tất các kiểm tra bắt buộc |

Sprint 1 đề xuất = DOC-01, BOOT-01, BOOT-02, AUTH-01, AUTH-02. Có thể chạy UX-01 và INT-01 độc lập; không để thiếu credential chặn phần local. Chưa thực hiện provider thật thì chỉ hoàn thành phần simulated của task tương ứng.

## Backlog có thể giao cho AI

| Task | Phạm vi / tài liệu đầu vào | Phụ thuộc | FR/AC | Tiêu chí hoàn thành và kiểm tra |
| --- | --- | --- | --- | --- |
| DOC-01 | Dùng bộ tài liệu hiện tại làm baseline; đối chiếu quyết định cho task | — | D-01–14 | Không còn quyết định trái nhau trong code sắp viết; EXT/UX được ghi riêng, không giả phê duyệt |
| UX-01 | Review prototype theo `prototype-review.md`; sửa lỗi được chấp nhận | — | AC-04–09, AC-25, design brief | Có bằng chứng desktop/mobile/keyboard/reduced-motion, trạng thái mỗi check và danh sách correction; không chỉ đọc code |
| BOOT-01 | `backend/`, `backend/shared/`, Compose infra, Alembic, requirements và script PowerShell | DOC-01 | FR-33–34, D-07–09 | Python 3.11; pin dependencies; DB rỗng migrate upgrade head được; seed người bán idempotent; health lỗi dependency trả 503; không có secret trong Git |
| BOOT-02 | React 18 + TypeScript + Vite + MUI; theme Concept B; router, API client, auth shell | DOC-01 | AC-30, design brief | Lockfile commit; npm ci/lint/typecheck/build pass; route bảo vệ và empty/loading/error; khóa versions tương thích, không tự nâng major stack |
| AUTH-01 | Auth endpoints và Gateway routing theo OpenAPI; session/keys theo data-rules | BOOT-01 | FR-31–34; AC-29–32 | Password hash, login lỗi chung, /me, rotation refresh, idle timeout và revoke logout; integration MySQL/Redis; test cookie Origin/CORS/401/503 |
| AUTH-02 | Form login, memory token, bootstrap refresh, logout, redirect | AUTH-01, BOOT-02 | AC-29–32 | UI→Gateway→auth→DB; lỗi không mất email, không submit đôi; refresh không lặp vô hạn; logout tab/socket; landing Dashboard khi có DASH-01, trước đó shell chỉ nghiệm thu một phần |
| DATA-01 | Migration customer/conversation/message/product/variant/order/FAQ/outbox theo data-rules | BOOT-01 | FR-10–15, FR-23–28 | UUID/enum/unique/FK/check/index/soft delete; seed hợp lệ; upgrade DB có seed; không chạy create_all thay migration |
| CUST-01 | Customer detail/list và notes, UI context panel | DATA-01, AUTH-02 | AC-10–12b | Upsert theo platform/account/user; không ghép cross-platform; note persist sau reload; hợp đồng internal upsert có auth |
| INBOX-01 | List/detail/messages/read/status/AI toggle, UI ba vùng | CUST-01 | AC-04–09, AC-20–21, AC-28 | Sắp xếp/lọc/pagination đúng; đọc là PATCH rõ ràng; status/ai/is_read độc lập; test empty/error/loading, mobile và focus |
| RT-01 | Redis outbox dispatcher→Socket.IO, session auth, reconnect/refetch | INBOX-01 | AC-09, AC-27–28 | Event schema/version đúng; dedupe; chỉ sau DB commit; logout disconnect; mất Pub/Sub không mất dữ liệu DB |
| PROD-01 | CRUD products/variants, stock update, ảnh local; UI quản lý | DATA-01, AUTH-02 | AC-13–14c | Giá nguyên; stock không âm; xóa mềm bảo toàn đơn; hết biến thể tự inactive; upload kiểm MIME/size/path; AI đọc catalog active |
| ORDER-01 | Tạo/list/detail/PATCH pending/status; modal tạo đơn và chi tiết | INBOX-01, PROD-01 | AC-22–26 | Giá lấy DB, version/idempotency; không giữ hàng PENDING; confirm/cancel nguyên tử; test hai đơn tranh hàng cuối, lặp cancel, snapshot và stale version |
| CFG-01 | FAQ, payment template, timeout 1–72h; UI settings | AUTH-02, DATA-01 | AC-17, AC-19b, AC-21b | CRUD và validation; secret không ra UI; không cấu hình bank thì không tự tạo bank; timeout persist |
| INT-01 | Thu thập và kiểm chứng đầu vào provider theo EXT-01–03 | — | FR-01–03, FR-17 | Ghi official URL/ngày/permissions/model/payload; credential nằm local secret; thử gọi tối thiểu có kiểm soát; không suy từ ví dụ cũ |
| SEND-01 | Platform send adapter + outgoing state/retry và UI recovery | INBOX-01, INT-01 | AC-03, AC-07 | Provider reject/timeout/disconnect có trạng thái thật; same message ID khi retry; kết quả không rõ không tự retry mù |
| FB-01 | OAuth Facebook, verify challenge/signature, durable webhook, receive/send | SEND-01, RT-01, INT-01 | AC-01, AC-03, AC-10, AC-12b | Raw body giữ nguyên qua Gateway; receipt trùng tạo 1 message; lỗi DB/Redis recovery; test account→Inbox ≤60s với bằng chứng live |
| ZALO-01 | OAuth Zalo OA, token refresh theo provider hiện hành, webhook/send | SEND-01, RT-01, INT-01 | AC-02–03, AC-10, AC-12b | OA only; lưu token mã hóa; validate signature theo tài liệu hiện hành; có live evidence; không chép TTL/token format cũ |
| AI-01 | Gemini adapter, structured output, FAQ/intent và handoff | CFG-01, FB-01 hoặc ZALO-01, EXT-01 | AC-15–21b | Kết quả schema-validated; không gửi khi lỗi; deadline 30s tính từ nhận; stale worker sau takeover không gửi; test deterministic + live smoke riêng |
| AI-02 | Flow nhiều sản phẩm, khách xác nhận, tạo/sửa đơn PENDING, collection timeout | AI-01, ORDER-01 | AC-15b, AC-18, AC-19b, AC-21c–22 | Dedupe task không tạo đơn đôi; backend validate giá/kho; không confirm tự động; reset context không tạo đơn khi collection timeout |
| DASH-01 | Stats và UI Dashboard | ORDER-01, RT-01 | AC-27–29 | Số liệu theo Asia/Ho_Chi_Minh, auto refresh từ event, đối chiếu query/seed; login landing Dashboard |
| QA-01 | E2E và failure scenarios trong test-plan | Các task liên quan | Toàn bộ AC | Có báo cáo PASS/FAIL/NOT RUN/BLOCKED, chỉ rõ local/simulation/live; lỗi chặn đã sửa; không ghi simulated là live |
| DEMO-01 | Hoàn thiện setup, script, runbook demo và snapshot bằng chứng | QA-01 | NFR 60s/30s/3s | Máy sạch chạy theo setup được; backup/restore DB thử trên local; demo bằng tài khoản test; không public service nội bộ |

## Nhánh React Native — bổ sung 2026-11-05

D-15 yêu cầu mobile dùng chung backend; lượt hiện tại chỉ làm tài liệu.
Xem [mobile-plan](mobile-plan.md). Expo/nền tảng/thiết bị còn cần chốt;
MOB-01 shell có thể độc lập, nhưng không đánh dấu auth/nghiệp vụ pass bằng mock.
M0–M4 hiện có giữ nguyên tiêu chí, mobile có bằng chứng riêng dưới đây.

| Task | Phạm vi | Phụ thuộc | FR/AC tái sử dụng | Tiêu chí hoàn thành |
| --- | --- | --- | --- | --- |
| MOB-00 | Phạm vi/kiến trúc/backlog native | D-15 | Các FR/AC của chức năng mobile | Đồng bộ PRD/Feature Spec/TDD và phân biệt đề xuất với code thực thi |
| MOB-01 | Chốt Expo/CLI, thiết bị; scaffold mobile TypeScript, theme/navigation | MOB-00, MOB-EXT-01 | AC-30 và UX native | Manifest/lockfile riêng, dependency tương thích; typecheck và mở shell trên nền tảng đã chọn; loading/error/Back/keyboard |
| MOB-02 | Auth native contract, backend và UI | MOB-01, AUTH-01 | FR-31–34, AC-29–32 | OpenAPI/examples/tests cập nhật; login/refresh/rotation/revoke thật, secure storage; không phá auth web; chốt logout theo phiên/thiết bị |
| MOB-03 | Inbox, chat, notes, tiếp quản AI, reconnect | MOB-02, CUST-01, INBOX-01, RT-01; SEND-01 cho gửi provider | AC-04–12b, AC-20–21, AC-28 | DB persist, retry cùng message ID, foreground refetch, trạng thái lỗi/empty; simulated và live ghi riêng |
| MOB-04 | Catalog đọc/chọn variant, đơn hàng và Dashboard | MOB-03, PROD-01, ORDER-01; DASH-01 cho thống kê | AC-13–14c, AC-22–29 trong phạm vi màn hình | Giá từ DB, pending không trừ kho, version/idempotency, tranh chấp web/app trả 409, thống kê thật |
| MOB-05 | Kiểm thử và demo web–native | MOB-02–04, QA-01 phần liên quan | Các AC trên được nghiệm thu riêng trên mobile | Thiết bị/emulator, OS/build ghi rõ; cùng dữ liệu web/app, auth và reconnect pass; không coi bundle pass là native QA |

AI-01/02 có implementation local ngày 2026-12-03: durable AI job/action, Gemini structured output,
FAQ từ cấu hình DB, thu thập/xác nhận thông tin, tạo/sửa PENDING và takeover fence. Unit tests
và offline migration compile pass; test luồng MySQL/Redis thật chưa chạy. Model metadata có
`gemini-3.8-flash`, nhưng generation trả HTTP 403 do project chưa bật billing, vì vậy EXT-01
và live AI chưa nghiệm thu. Chi tiết bằng chứng và lệnh xem [trạng thái dự án](project-status.md).

## Hợp đồng giao task (áp dụng cả web và mobile)

Một task ghi: **ID, mục tiêu, FR/AC, tài liệu cần đọc, dependency đã có, phạm vi file/service, đầu ra, cách kiểm tra**. Kết quả bàn giao gồm diff, lệnh/kết quả thực chạy, migration/contract đổi gì, hạn chế và bước tiếp theo. Task chỉ cập nhật DONE khi có bằng chứng tương ứng; task cần live có thể ghi `LOCAL PASS / LIVE BLOCKED`, không gộp thành DONE.

Ví dụ AUTH-01: dùng OpenAPI auth và data-rules §7; triển khai login/me/refresh/logout qua Gateway, migration users và seed; kiểm thử đúng/sai password, rotation, idle, token sau logout và Redis down; không làm register, staff hoặc reset password.

## Definition of Done theo mốc

- M0: lệnh setup backend/frontend được chạy thật; auth e2e và revoke pass; không cần Gemini credential.
- M1: seed không tạo dữ liệu nền tảng thật; API và UI dùng cùng enums, reload không mất notes/messages.
- M2: các test kho/concurrency dùng MySQL, không dùng SQLite thay bằng chứng lock.
- M3: hai nền tảng có bằng chứng live riêng; AI không tự xác nhận; loss/retry không mất incoming đã ACK.
- M4: người dùng xem được evidence và danh sách giới hạn; checklist prototype chưa chạy không tự đổi thành accepted.
