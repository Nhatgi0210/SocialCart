# Runbook demo và vận hành trên máy sạch (DEMO-01)

Tài liệu này hướng dẫn cài đặt, chạy demo end-to-end toàn bộ luồng SocialCart M4 trên máy sạch, kiểm tra tình huống mất kết nối và sao lưu/khôi phục dữ liệu. Chỉ dùng tài khoản demo/test; không dùng credential thật và không public port nội bộ.

## 1. Điều kiện máy sạch

- **Python**: `3.11.x` (xem `.python-version`).
- **Node.js / npm**: Node `24.14.0` (xem `.node-version`).
- **Docker Desktop**: chạy container MySQL `8.0.44` và Redis `7.4.7` theo [docker-compose.yml](../docker-compose.yml).
- **PowerShell 5.1+** (Windows).

## 2. Khởi tạo môi trường và dữ liệu demo

Từ root repository trong PowerShell:

```powershell
# 1) Tạo .env local từ mẫu và điền giá trị local (không commit .env)
Copy-Item .env.example .env

# 2) Tạo virtualenv Python 3.11 và cài dependencies đã khóa
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.lock.txt

# 3) Bật hạ tầng MySQL 8.0.44 + Redis 7.4.7
docker compose up -d --wait mysql redis

# 4) Sinh cặp khóa RSA JWT và ENCRYPTION_KEY local
.\.venv\Scripts\python.exe scripts/init-local-keys.py

# 5) Chạy migration tới bản mới nhất và seed dữ liệu demo
.\.venv\Scripts\python.exe -X utf8 -m alembic -c backend/shared/db/alembic.ini upgrade head
.\.venv\Scripts\python.exe -X utf8 scripts/seed-demo.py --all
.\.venv\Scripts\python.exe -X utf8 scripts/seed-inbox-demo.py

# 6) Cài frontend từ lockfile
npm.cmd --prefix frontend ci --no-audit
```

> [!NOTE]
> Nếu dùng toolchain cục bộ đã tải sẵn (`.cache/toolchain`), nạp trước bằng `. .\scripts\use-local-toolchain.ps1`.

## 3. Khởi động hệ thống M4

Mở hai cửa sổ PowerShell ở root repository:

**Cửa sổ 1 (Backend M4 — Gateway :8000 + các service nội bộ loopback 8001–8010):**

```powershell
.\scripts\start-services.ps1 -Milestone M4
Invoke-WebRequest http://127.0.0.1:8000/health
Invoke-WebRequest http://127.0.0.1:8008/health
```

**Cửa sổ 2 (Frontend Vite :5173):**

```powershell
npm.cmd --prefix frontend run dev
```

Truy cập [http://localhost:5173](http://localhost:5173).

## 4. Kịch bản demo end-to-end

1. **Đăng nhập (AC-29, AC-30):**
   - Truy cập trực tiếp `http://localhost:5173/orders` khi chưa đăng nhập → tự chuyển về `/login`.
   - Nhập sai mật khẩu → thông báo chung *"Email hoặc mật khẩu không đúng."*, giữ lại email.
   - Đăng nhập bằng tài khoản `SEED_SELLER_EMAIL` / `SEED_SELLER_PASSWORD` trong `.env` → chuyển về `/dashboard`.
2. **Dashboard số liệu thật từ MySQL (AC-27):**
   - Kiểm tra 5 thẻ: *Hội thoại mới hôm nay*, *Cần xử lý*, *Hội thoại chưa xử lý*, *Đơn chờ xác nhận*, *Sản phẩm sắp / hết hàng* cùng ngày thống kê `Asia/Ho_Chi_Minh`.
   - Nhấn từng thẻ để chuyển đúng bộ lọc (`/inbox?status=NEW`, `/inbox?ai_status=NEEDS_SELLER`, `/orders?status=PENDING`, `/products?low_stock=true`).
3. **Realtime & Badge Inbox (AC-27, AC-28):**
   - Để một tab ở `/dashboard`, mở PowerShell tạo tin nhắn giả lập local:
     ```powershell
     .\.venv\Scripts\python.exe -X utf8 scripts/seed-inbox-demo.py --message "Khách hỏi mua áo size M"
     ```
   - Quan sát badge chưa đọc trên menu **Hội thoại** và số liệu Dashboard tự cập nhật không cần F5.
4. **Hội thoại, Sản phẩm và Đơn hàng (AC-04..26):**
   - Vào **Hội thoại**, mở cuộc chat, ghi chú khách hàng, bật/tắt AI (*Tiếp quản* / *Bật lại AI*).
   - Tạo đơn thủ công ở trạng thái **Chờ xác nhận** → kiểm tra tồn kho chưa bị trừ, Dashboard tăng *Đơn chờ xác nhận*.
   - **Xác nhận đơn** → tồn kho giảm đúng số lượng; thử **Hủy đơn** trên một đơn đã xác nhận → tồn kho hoàn đúng một lần.
5. **Tình huống mất kết nối và phục hồi (T-RT-01):**
   - Dừng tạm `realtime-service` (`Stop-Process` theo `logs/pids/realtime-service.pid`) hoặc tắt Redis → banner cảnh báo *"Mất kết nối cập nhật trực tiếp"* xuất hiện, dữ liệu DB vẫn an toàn.
   - Khởi động lại `.\scripts\start-services.ps1 -Service realtime-service` → socket tự nối lại và refetch dữ liệu mới nhất.
6. **Đăng xuất nhiều tab (AC-31, AC-32):**
   - Mở 2 tab đã đăng nhập; đăng xuất ở tab A → tab B tự về `/login` và token cũ bị từ chối (401).

## 5. Sao lưu & khôi phục MySQL (Backup / Restore)

Sao lưu ra thư mục `backups/` (đã nằm trong `.gitignore`):

```powershell
.\scripts\backup-db.ps1
```

Khôi phục từ file sao lưu (yêu cầu xác nhận `YES` hoặc truyền `-Force`):

```powershell
.\scripts\restore-db.ps1 -BackupFile .\backups\socialcart_YYYYMMDD_HHMMSS.sql -Force
```

> [!WARNING]
> Không dùng `DROP DATABASE` hoặc xóa volume Docker làm bước xử lý sự cố mặc định. Luôn chạy backup trước khi thử nghiệm thay đổi dữ liệu.

## 6. Bảo mật và dọn dẹp sau demo

- Chỉ expose Gateway (`:8000`) và Frontend (`:5173`) khi demo local; các service `8001`–`8010`, MySQL (`3306`) và Redis (`6379`) chỉ bind `127.0.0.1`.
- Không commit `.env`, `keys/`, `backups/`, `logs/`, hoặc dữ liệu khách hàng thật.
- Log từng service nằm tại `logs/<service-name>.log` và `logs/<service-name>.error.log`.
- Dừng toàn bộ backend và hạ tầng giữ nguyên volume:

```powershell
.\scripts\stop-services.ps1
docker compose stop
```
