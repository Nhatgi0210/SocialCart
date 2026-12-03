# Chạy SocialCart tại local

## Cài đặt và tích hợp nền tảng

FAQ, template thanh toán, timeout và các service nhận/gửi ở mốc M3. Xem
[hướng dẫn cấu hình, tài khoản/quyền và callback](platform-integration.md).

## Đơn hàng với dữ liệu demo

Với MySQL/Redis, `.env` và RSA key đã cấu hình, chạy từ root trong PowerShell.
Nếu DB từng chạy RT-01 local với `published_at`, xem mục đồng bộ schema bên dưới
để đổi sang `sent_at` trước khi nâng migration:

```powershell
. .\scripts\use-local-toolchain.ps1
python -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head
python -X utf8 scripts/seed-demo.py --all
python -X utf8 scripts/seed-inbox-demo.py
.\scripts\stop-services.ps1
.\scripts\start-services.ps1 -Milestone M2
npm.cmd --prefix frontend run dev
```

M2 bật Gateway, Auth, Khách hàng, Hội thoại, Sản phẩm, Đơn hàng và Realtime.
Kiểm order-service qua [localhost:8005/health](http://localhost:8005/health).

1. Mở [Hội thoại](http://localhost:5173/inbox), chọn một cuộc chat demo và nhấn
   **Tạo đơn hàng thủ công** trong panel thông tin. Trên màn hình nhỏ, mở **Thông tin khách**.
2. Điền số điện thoại demo `0900000000`, địa chỉ và chọn một biến thể. Lưu rồi kiểm đơn
   **Chờ xác nhận**. Sửa số lượng trong chi tiết và kiểm tồn hiện tại ở mục **Sản phẩm**.
3. Xác nhận đơn rồi kiểm tồn đã giảm theo số lượng. Chuyển sang **Đang giao** rồi
   **Hủy đơn** để thấy tồn được hoàn. Với đơn khác, thử **Hoàn thành đơn** sau khi chuyển giao.
4. Thử đổi tên hoặc giá trong **Sản phẩm** và mở lại đơn cũ để kiểm snapshot.

## Sản phẩm và tồn kho với dữ liệu demo

Từ root repository, với `.env` local đã trỏ vào MySQL/Redis và Node theo
[`.node-version`](../.node-version), chạy trong PowerShell:

```powershell
. .\scripts\use-local-toolchain.ps1
python -m pip install -r backend/requirements-dev.lock.txt
docker compose up -d --wait mysql redis
python scripts/init-local-keys.py
python -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head
python -X utf8 scripts/seed-demo.py --all
.\scripts\start-services.ps1 -Milestone M0
.\scripts\start-services.ps1 -Service product-service
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Nếu `.venv` tạo bằng uv, có thể thay dòng pip bằng
`uv pip install --python .venv/Scripts/python.exe -r backend/requirements-dev.lock.txt`.
Nếu dùng MySQL riêng qua Workbench, đặt `DATABASE_URL` cho schema local và chỉ
bật dịch vụ `redis` bằng Compose. Alembic nâng tới revision hiện hành, gồm cả thay đổi
độ dài tên sản phẩm ở `0004_product_name_length`.
Seed `--all` tạo người bán từ cấu hình `SEED_SELLER_*` và thêm catalog mẫu khi
bảng sản phẩm còn rỗng. Có thể dùng `--seller-only` để tự tạo catalog từ UI.

Đăng nhập tại [localhost:5173/products](http://localhost:5173/products). Vào **Sản phẩm**
và tạo **Áo demo** với ảnh PNG, biến thể **Size M**, giá 150.000 VNĐ, tồn 10 và ngưỡng 2.
Tải lại trang để kiểm ảnh và tổng tồn. Sửa tồn thành 2 rồi 0 để thấy nhãn sắp hết và hết hàng.
Xóa biến thể duy nhất để kiểm sản phẩm tự chuyển **Ngừng bán**. Thêm biến thể mới rồi đổi
trạng thái thành **Đang bán** trong **Sửa sản phẩm**. Cuối cùng xóa sản phẩm và kiểm danh sách.

API đi qua Gateway cổng 8000. Ảnh JPEG/PNG/WebP tối đa 5 MiB lưu trong
`PRODUCT_IMAGE_DIR` và tải qua `PRODUCT_IMAGE_PUBLIC_BASE_URL` (mặc định localhost).
Dừng bằng Ctrl+C ở terminal Vite và `.\scripts\stop-services.ps1` cho backend.

## Khách hàng và Inbox với dữ liệu demo

Sau khi cấu hình MySQL/Redis local, cài dependencies và tạo RSA key theo hướng dẫn dưới,
chạy từ root trong PowerShell:

```powershell
. .\scripts\use-local-toolchain.ps1
python -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head
python -X utf8 scripts/seed-demo.py --seller-only
python -X utf8 scripts/seed-inbox-demo.py
.\scripts\start-services.ps1 -Milestone M1
npm.cmd --prefix frontend run dev
```

Đăng nhập tại [localhost:5173](http://localhost:5173) bằng người bán đã seed.
Vào **Khách hàng** hoặc **Hội thoại** để xem dữ liệu MySQL. Seed Inbox yêu cầu
`APP_ENV=local` và tạo 3 hồ sơ có nhãn `[Demo]`, 12 hội thoại và 44 tin nhắn mẫu.
Chạy lại giữ nguyên ghi chú và trạng thái người bán đã chỉnh. Nếu MySQL local đã chiếm
cổng 3306, cấu hình `DATABASE_URL` cho DB local đó và chỉ bật Redis qua Compose.

Service khách hàng chạy cổng 8003 và hội thoại chạy cổng 8002. UI gọi Gateway cổng 8000.
Endpoint upsert nội bộ cần `INTERNAL_SERVICE_TOKEN` ở backend. Demo đọc tin, lưu ghi chú
và đổi trạng thái trực tiếp trên MySQL. Gửi tin qua nền tảng thuộc SEND-01; AI worker thuộc
AI-01/02 và realtime Inbox thuộc RT-01; xem các phần tương ứng bên dưới.

## Realtime Inbox — RT-01

Sau migration và seed Inbox ở trên, `start-services.ps1 -Milestone M1` chạy cả
`realtime-service` tại loopback cổng 8009. Nếu M1 đang chạy từ bản cũ, dừng rồi chạy
lại các service để nạp code mới. Đặt `VITE_SOCKET_URL=http://localhost:8009` cùng
hostname với UI/API; origin UI phải có trong `CORS_ALLOWED_ORIGINS`.
Frontend cần `npm.cmd --prefix frontend ci` để lấy Socket.IO client đã khóa.

Migration `0005_realtime_outbox` tạo bảng outbox. Realtime tự chạy dispatcher và subscriber;
không cần Celery cho RT-01. Redis mất kết nối không rollback thay đổi Inbox đã commit:
outbox giữ pending, thử lại sau 5 giây; khi reconnect client refetch API. Badge menu
Hội thoại lấy số hội thoại chưa đọc từ API, không cộng số lần nhận event.
Đơn hàng phát sự kiện sau commit. Producer tin thật và Dashboard sẽ nối ở các task tương ứng. Để tạo tin đến
giả lập cho hội thoại của [Demo] Minh và kiểm badge/reconnect, chạy từ root sau khi
seed Inbox (chỉ `APP_ENV=local`):

```powershell
python -X utf8 scripts/seed-inbox-demo.py --message "Tin nhắn thử realtime"
```

Nếu hội thoại đã chưa đọc, mở lại hội thoại để đánh dấu đã đọc rồi thử lại.

Kiểm thủ công còn cần chạy: mở Inbox ở hai tab, đổi trạng thái/tiếp quản tại tab A,
xác nhận tab B cập nhật không F5; ngắt/phục hồi realtime và kiểm cảnh báo/tải lại;
logout và kiểm cả hai tab về login. Đối chiếu DB/outbox và không dùng provider thật.
Lượt 2026-11-16 đã kiểm transport tự động và client mô phỏng, **chưa kiểm browser**.
Xem [lệnh, kết quả và giới hạn](realtime-verification.md).

Auth web đã kiểm browser local ngày 2026-11-10; xem [auth-verification](auth-verification.md).
Sau pull lượt auth này, cài lại `backend/requirements-dev.lock.txt` để lấy PyMySQL 1.1.1
đã khóa tương thích pre-ping. Credentials seller nằm trong `.env`; không dùng mock account.
Khôi phục phiên và logout nhiều tab đã có trên Chromium localhost; RT-01 có kiểm
socket logout qua TCP riêng, chưa chạy lại browser nhiều tab với realtime.

### Đồng bộ nếu đã chạy bản RT-01 local trước commit cfc1afb

Trong đúng schema trỏ bởi `DATABASE_URL`, chạy `SELECT version_num FROM alembic_version;`
trong Workbench. Nếu revision là `0004_product_name_length`, chạy `alembic upgrade head`
theo bước trên. Nếu revision là `0005_realtime_outbox`, chạy
`SHOW COLUMNS FROM realtime_outbox;`. Cột `sent_at` cho biết schema đã theo bản trên main.

Chỉ khi revision là `0005_realtime_outbox` và cột là `published_at` từ bản local,
dừng service, sao lưu DB và chạy một lần câu SQL sau. Hai bản dùng cùng revision nên
Alembic không tự phát hiện khác biệt. Câu SQL giữ các hàng và giá trị thời điểm đã publish.

```sql
ALTER TABLE realtime_outbox
  RENAME COLUMN published_at TO sent_at,
  DROP INDEX ix_realtime_outbox_pending,
  ADD INDEX ix_realtime_outbox_pending (sent_at, next_attempt_at, created_at),
  ADD CONSTRAINT ck_realtime_attempts_nonneg CHECK (attempt_count >= 0);
```

Kiểm tra lại cột `sent_at` rồi khởi động service theo hướng dẫn ở trên.

## Baseline đã kiểm ngày 2026-11-10

Python **3.11.18**, Node **24.14.0**, npm **11.9.0**, MySQL **8.0.44**, Redis **7.4.7**.
Compose pin patch/digest. Xem [bằng chứng và cách chạy lại](foundation-verification.md).
Backend/validator có lock `backend/requirements-dev.lock.txt` cho Windows/Python 3.11.
Trên máy hiện tại: `. .\scripts\use-local-toolchain.ps1` chọn Python/Node đúng trong terminal,
bật UTF-8 cho đường dẫn và thông báo tiếng Việt. Không ghi PATH hệ thống.
Các giới hạn mô phỏng/baseline cũ ở phần dưới là lịch sử; browser E2E vẫn chưa kiểm.

```powershell
docker compose up -d --wait mysql redis
.\.venv\Scripts\python.exe -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head
```

Head hiện tại là `0007_platform_delivery`. MySQL Docker dùng 3306; Wamp phải dùng cổng khác
hoặc dừng trước khi chạy Compose. Database Wamp không được chuyển/xóa tự động.
Secret, keys và thư mục cache đều ở local. Không copy `.env.example` đè `.env` đang dùng.

Cập nhật 2026-11-09. **Hiện có:** prototype; Gateway/auth login/me/refresh/logout, Compose, Alembic và scripts; frontend React/TypeScript/MUI/auth shell. **Chưa kiểm chứng:** migration/seed/auth trên MySQL/Redis thật và browser E2E. Nghiệp vụ chưa triển khai. Xem [báo cáo trạng thái](project-status.md). Các lệnh backend dưới đây cần Python 3.11 và MySQL/Redis sẵn sàng; test mô phỏng không chứng minh runtime đã pass.

## React Native — mới có kế hoạch

Theo D-15 ngày 2026-11-05, sẽ bổ sung client riêng `mobile/`; hiện chưa scaffold,
chưa có manifest/lockfile hoặc lệnh npm mobile. Xem [mobile-plan](mobile-plan.md).
MOB-01 chốt Expo/CLI, Node/SDK tương thích và thiết bị trước khi ghi lệnh chạy.
App gọi Gateway, không kết nối MySQL trực tiếp. Điện thoại không dùng localhost của PC;
cần cấu hình địa chỉ Gateway truy cập được khi bắt đầu tích hợp. Không mở các port DB/service nội bộ.

## 1. Chạy được ngay: prototype

Từ root repository, trong PowerShell:

```powershell
python -m http.server 5500 --bind 127.0.0.1 --directory prototype
```

Mở `http://127.0.0.1:5500`. Tài khoản minh họa nằm trong `prototype/mock-data.js`; không dùng cho ứng dụng thật. Dữ liệu reset khi reload; không có API, DB hay Gemini thật. Dừng server bằng Ctrl+C. Hình/font ngoài có thể cần Internet.

## 2. Môi trường mục tiêu sau BOOT-01/02

| Thành phần | Baseline / cách khóa |
| --- | --- |
| Python | 3.11 theo TDD; ghi patch thực chạy trong báo cáo BOOT-01 |
| Node.js | 24.14.0 trong `.node-version`; npm 11.9.0, Vite 7.3.7; dependency khóa exact và `frontend/package-lock.json` |
| Backend | FastAPI 0.115.x, SQLAlchemy 2.x, Pydantic 2.x, Alembic; pin patch trong requirements đã kiểm thử |
| Frontend | React 18.3.1, TypeScript 5.9.3, MUI 5.18.0, TanStack Query 5, Zustand 5, Router 6; xem package.json/lockfile |
| Hạ tầng | MySQL 8.0, Redis 7, Docker Compose v2; Compose hiện mới pin major tag, còn phải khóa patch/digest ở BOOT-01 |
| Worker | AI-01 hiện dùng background poll trong ai-service; Celery chưa tham gia luồng AI này |
| Tích hợp | ngrok và tài khoản test Facebook/Zalo OA; Gemini model xác minh trong INT-01 |

Không coi version đang có trên máy là version đã chốt cho dự án. Không tự thay major stack chỉ vì scaffold mặc định dùng phiên bản mới.

## 3. Cấu hình

### MySQL local có sẵn (Wamp / Workbench)

Không cần khởi động thêm MySQL Docker nếu MySQL local đang dùng port 3306.
Chạy [data/init.sql](../data/init.sql) trong Workbench để tạo schema, cấu hình
`DATABASE_URL` trong `.env`, rồi chạy Alembic như mục 4. Chỉ tạo schema bằng
SQL; toàn bộ bảng do migration quản lý. Xem [hướng dẫn database](../data/README.md).
Máy local đã kiểm chứng ngày 2026-11-05 chạy MySQL 9.1.0/Python 3.12.5;
đây không thay thế baseline MySQL 8.0/Python 3.11.

Hiện có thể tạo cấu hình local từ mẫu:

```powershell
Copy-Item -LiteralPath '.env.example' -Destination '.env'
```

Điền DB password, keys và secrets tại local; `.env` không commit. Dùng `.env.example` làm danh mục biến chính thức. `.env` root dùng cho backend/Compose; Vite sau BOOT-02 có `envDir: '..'`, chỉ expose `VITE_*`. `SEED_SELLER_NAME` mặc định `Seller`; seed mới dùng Argon2id, auth vẫn đọc hash bcrypt cũ. Mật khẩu seed dài 8–1024 ký tự, giữ nguyên khoảng trắng. Seed lặp không thay password/name hiện có. Chạy upgrade tới `0002_user_name` trước khi chạy auth mới.

JWT dùng cặp RSA key riêng; BOOT-01 phải cung cấp `scripts/init-local-keys.py` tạo `keys/private.pem` và `keys/public.pem` nếu chưa có, không ghi đè key hiện tại. `ENCRYPTION_KEY` là hex 32 bytes và không đổi khi DB còn token đã mã hóa. Seed người bán đọc `SEED_SELLER_EMAIL`/`SEED_SELLER_PASSWORD`, không in mật khẩu. Cấu hình theo service: auth không bắt buộc Gemini/Facebook/Zalo secret; chỉ adapter được bật mới yêu cầu credential tương ứng.

## 4. Khởi tạo sau BOOT-01/02

Chỉ chạy khi các file được nêu đã có. Task BOOT phải cập nhật mục này nếu giao diện lệnh thay đổi và ghi kết quả thực thi.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe scripts/init-local-keys.py
docker compose up -d mysql redis
.\.venv\Scripts\python.exe -m alembic -c backend/shared/db/alembic.ini upgrade head
.\.venv\Scripts\python.exe scripts/seed-demo.py --seller-only
npm.cmd --prefix frontend ci
```

`backend/requirements-dev.txt` là dependency dev tổng hợp các service, phải được tạo ở BOOT-01. Alembic config dùng đường dẫn tương đối với chính config; không phụ thuộc terminal đang ở thư mục shared. Seed seller-only là bắt buộc cho auth, seed catalog/conversation demo là tùy chọn và chỉ local/test.

### Chạy riêng frontend BOOT-02

Không cần credential nền tảng/Gemini để cài và build frontend. Từ root với Node 24.14.0:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Mở `http://localhost:5173`. Vite lắng nghe loopback `127.0.0.1:5173`; `VITE_API_URL` mặc định `http://localhost:8000/api/v1` khi chưa có `.env`. Chỉ biến `VITE_*` được đưa vào bundle. Dùng seller từ seed, không dùng tài khoản mock prototype. UI khởi động gọi refresh cookie qua Gateway: thiếu cookie trả 401; hạ tầng auth lỗi trả 503 và có nút thử lại. Backend đã có implementation nhưng chưa kiểm browser E2E. Không có đăng nhập giả hoặc bỏ qua route protection. Test frontend dùng HTTP mô phỏng có nhãn riêng.

Theme Outfit tải từ Google Fonts và có fallback Segoe UI/system khi offline.
`/dashboard` vẫn là shell, chưa đáp ứng đầy đủ AC-29/DASH-01. Socket.IO đã nối RT-01;
evidence transport và phần browser còn thiếu ở báo cáo realtime.

## 5. Khởi động sau BOOT

Script mục tiêu `scripts/start-services.ps1` chạy service nền với log và PID theo từng service; trên Windows dùng tiến trình ẩn, không mở hàng loạt cửa sổ. Script hỗ trợ chọn service cho mốc đang làm và dừng đúng tiến trình do nó tạo.

Script nền không dùng `--reload` để PID theo dõi đúng tiến trình server;
khi cần reload dùng lệnh foreground bên dưới. Stdout lưu `logs/<service>.log`,
stderr lưu `logs/<service>.error.log`. Đường dẫn có dấu/khoảng trắng được quote;
PYTHONPATH của tiến trình gọi được khôi phục sau khi khởi động.

Lệnh chạy một service từ root để debug:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'backend'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend/auth-service --host 127.0.0.1 --port 8001 --reload
```

Thay tên/port theo TDD. M0 cần Gateway/auth; M1/M2 thêm service liên quan, chưa cần bật tất cả 11 service. Dùng hostname `localhost` nhất quán cho UI/API/socket trong trình duyệt để refresh cookie same-site hoạt động; nếu chọn `127.0.0.1`, đổi đồng bộ VITE URLs và origin, không trộn hai hostname. Frontend:

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1
```

AI worker được khởi động cùng ai-service bằng background task và poll `ai_jobs` trong MySQL;
không chạy thêm Celery process. Dùng `start-services.ps1 -Milestone M3` để khởi động ai-service
cùng conversation/order/product/webhook/platform services. Tất cả process phải dùng cùng
DATABASE_URL, INTERNAL_SERVICE_TOKEN và cấu hình Redis; message live còn cần platform account
đã kết nối và webhook HTTPS như mục 6.

## 6. AI-01/02 local

Migration `0008_ai_workflow` thêm `ai_jobs`, `ai_actions`, deadline context và generation fence
trên outbox. Worker chỉ xếp job khi `AI_ENABLED=true`, có `GEMINI_API_KEY`, `GEMINI_MODEL` và
hội thoại đang `AI_HANDLING`. Mặc định giữ `AI_ENABLED=false`.

Trước khi bật AI, chạy từ PowerShell ở root:

```powershell
. .\scripts\use-local-toolchain.ps1
.\.venv\Scripts\python.exe -X utf8 scripts/check-gemini.py
.\.venv\Scripts\python.exe -X utf8 scripts/check-gemini.py --smoke
```

Lệnh đầu kiểm metadata của đúng model/key; `--smoke` gửi một JSON tổng hợp nhỏ, không chứa
dữ liệu khách hàng. Chỉ khi structured generation PASS mới đặt `AI_ENABLED=true` trong `.env`
và khởi động lại ai-service. Không gửi API key qua chat hoặc commit `.env`. Ngày 2026-12-03
project hiện tại liệt kê `gemini-3.8-flash`, nhưng generation trả HTTP 403 do project chưa bật
billing; vì thế local AI worker sẽ chuyển job sang NEEDS_SELLER cho đến khi smoke pass.

Để kiểm local qua MySQL/Redis, cần DB thử riêng có tên bắt đầu `socialcart_test_` và Redis DB 15,
sau đó đặt `SC_TEST_DATABASE_URL`/`SC_TEST_REDIS_URL` theo cách ly mô tả trong test. Không trỏ
hai biến này vào database ứng dụng. Chạy unit checks bằng:

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest backend/tests/test_ai_workflow.py -q -p no:cacheprovider
```

Full webhook → Gemini → provider cần EXT-01 và tài khoản/callback live cho FB/Zalo; simulated
provider hoặc metadata model không chứng minh end-to-end live.

## 7. Webhook sau INT-01

```powershell
ngrok http 8000
```

Callback `https://<domain-được-cấp>/webhooks/facebook` và `/webhooks/zalo` qua Gateway. Không public trực tiếp DB/Redis/service nội bộ. Gateway giữ nguyên raw bytes/body/signature headers. Verify token dùng đúng `FB_WEBHOOK_VERIFY_TOKEN`. OAuth callback ở `/api/v1/connections/<platform>/oauth/callback`. Chỉ đăng ký webhook sau khi verify signature/durable receipt đã có; không dùng endpoint mô phỏng làm bằng chứng live.

## 8. Kiểm tra sau khi có implementation

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run test -- --run
npm.cmd --prefix frontend run build
git diff --check
```

BOOT-02 phải cung cấp đúng các npm script trên. Backend tests cần cấu hình DB test riêng và Redis DB test; không chạy migration cleanup vào dữ liệu demo/người dùng. Kiểm tra `/health` của service đang bật: 200 khi dependency cần thiết sẵn sàng, 503 khi chưa sẵn sàng; không lộ connection string.

Test mặc định dùng fakeredis/Lua và DB mock. Test integration tự skip nếu thiếu biến dưới đây; chỉ trỏ vào DB test riêng đã tạo và Redis DB 15 được dành riêng (không dùng dữ liệu app):

```powershell
$env:SC_TEST_DATABASE_URL = 'mysql+aiomysql://TEST_USER:TEST_PASSWORD@127.0.0.1:3306/socialcart_test_auth'
$env:SC_TEST_REDIS_URL = 'redis://127.0.0.1:6379/15'
.\.venv\Scripts\python.exe -m pytest backend/tests/test_auth_integration.py -v
```

Test integration tự upgrade Alembic tới head, tạo seller UUID riêng rồi kiểm login/me/concurrent refresh/logout/revoke qua Gateway ASGI. Không mở browser; không DROP/FLUSHDB. Chỉ xóa seller/session của test; giữ schema. SQL offline trên Windows dùng `.\.venv\Scripts\python.exe -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head --sql`; không coi SQL offline là migration đã chạy lên DB. Lệnh integration chưa được thực thi thành công trong báo cáo hiện tại.

Công cụ kiểm tra tài liệu đã có, độc lập ứng dụng: cài `scripts/requirements-docs.txt` vào virtualenv riêng rồi chạy `python scripts/validate-docs.py`. Nó kiểm OpenAPI/examples, link file local và truy vết AC; không chạy ứng dụng hay gọi provider.

## 9. Lỗi thường gặp và vận hành demo

| Hiện tượng | Kiểm tra |
| --- | --- |
| Thiếu manifest/Compose/migration | Task BOOT chưa làm; không coi là lỗi môi trường |
| 401 lặp | Cookie credentials, Origin/CORS, RSA public key, issuer/audience, session Redis; không loop refresh vô hạn |
| Không nhận webhook | Callback thực tế, Gateway route, signature, receipt/outbox, provider delivery log |
| Có message nhưng AI im lặng | `ai_status`, job/lease, `AI_ENABLED`, model/key, deadline và provider status; HTTP 403 từ Gemini cần xử lý billing/tier; không bật AI ngầm |
| Socket mất cập nhật | Session/socket auth, Redis Pub/Sub, reconnect/refetch; dữ liệu DB vẫn là nguồn chuẩn |

DEMO-01 phải ghi lệnh backup/restore đã thử trên DB local, đường dẫn log, cách restart và replay outbox. Dừng app bằng script/PID hoặc Ctrl+C; `docker compose stop` giữ volume. Không dùng DROP DATABASE hay xóa volume làm bước debug mặc định. Production deploy là mốc riêng, chưa được chứng nhận bởi hướng dẫn demo này.
