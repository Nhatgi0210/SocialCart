# Quy tắc dữ liệu và giao dịch V1

Baseline kỹ thuật 2026-10-19, đọc cùng [decision log](decisions.md), [TDD](technical-design.md) và [OpenAPI](api/openapi.yaml). Đây là quy tắc cho implementation, chưa phải schema đang chạy. Mô hình ví dụ trong TDD phải được bổ sung các trường/ràng buộc dưới đây khi viết migration.

## 1. Kiểu dữ liệu và xác thực

- ID nội bộ UUID dạng chuỗi canonical 36 ký tự. ID nền tảng là chuỗi opaque; không ép integer. `order_code` duy nhất, phục vụ hiển thị, không thay PK.
- Tiền nguyên VNĐ: `1..2147483647` cho giá bán/tổng đơn; không nhận giá từ frontend/LLM làm nguồn tính tiền. Tổng = tổng `quantity * unit_price`, kiểm tra tràn trước ghi. Không tự thêm phí ship/hoàn tiền/payment status ngoài hợp đồng V1.
- Timestamp lưu UTC (MySQL `DATETIME(6)` theo quy ước UTC); serialize RFC 3339 `Z`. UI hiển thị `Asia/Ho_Chi_Minh`; “hôm nay” Dashboard tính theo múi giờ này.
- Chuỗi trim; tên 1–100 ký tự, địa chỉ 1–500; SĐT lưu chuỗi 10–11 chữ số theo Feature Spec, không làm mất số 0 đầu. Không nhận khoảng trắng-only. Nội dung tin nhắn text 1–10000 ký tự. Quantity integer 1–1000000, stock integer 0–2147483647.
- Pagination `page>=1`, `limit=1..100` mặc định 20. Tìm kiếm theo tên không phân biệt hoa thường; cùng timestamp thì ID làm khóa sắp xếp phụ.
- Soft delete sản phẩm/biến thể đã được tham chiếu; snapshot đơn vẫn nguyên vẹn. `deleted_at` loại khỏi catalog hiện tại; không cascade xóa order item. Không còn biến thể chưa xóa thì product chuyển `INACTIVE`.

## 2. Enum chuẩn

| Trường | Giá trị API/DB | Nhãn UI |
| --- | --- | --- |
| platform | `FACEBOOK`, `ZALO` | Facebook, Zalo OA |
| conversation.status | `NEW`, `IN_PROGRESS`, `RESOLVED` | Mới, Đang xử lý, Đã xử lý |
| conversation.ai_status | `AI_HANDLING`, `NEEDS_SELLER`, `SELLER_HANDLING` | AI đang xử lý, Cần người bán, Người bán đang xử lý |
| conversation.is_read | boolean | Đã đọc/chưa đọc, độc lập hai trường trên |
| message.sender | `CUSTOMER`, `SELLER`, `AI` | Khách, Người bán, AI |
| message.status | `SENDING`, `SENT`, `FAILED` | Đang gửi, Đã gửi, Gửi thất bại |
| order.status | `PENDING`, `CONFIRMED`, `SHIPPING`, `COMPLETED`, `CANCELLED` | Chờ xác nhận, Đã xác nhận, Đang giao, Hoàn thành, Đã hủy |
| product.status | `ACTIVE`, `INACTIVE` | Đang bán, Ngừng bán |
| connection.status | `CONNECTED`, `DISCONNECTED`, `ERROR` | Đã kết nối, Chưa kết nối, Lỗi kết nối |

`NEEDS_SELLER` không phải trạng thái xử lý. Đơn hoàn thành không tự động biến hội thoại thành `RESOLVED`. Khách nhắn mới làm `is_read=false`, `status=NEW` nếu trước đó `RESOLVED`; giữ nguyên trạng thái tiếp quản AI.

## 3. Sở hữu bảng và migration

Baseline schema 2026-11-10: migration `0003_contract_fields` bổ sung field theo contract,
JSON FAQ/context, ngưỡng tồn kho không âm, tổng đơn tối thiểu 1 và FK ghép đảm bảo
conversation thuộc customer của đơn. Alias API/DB và dữ liệu tính ở
[foundation-verification](foundation-verification.md). Không sửa migration đã áp dụng;
data sai constraint phải được chủ dữ liệu xử lý trước upgrade, không tự xóa/sửa để pass.

| Owner | Bảng |
| --- | --- |
| auth | users, auth session metadata trong Redis |
| platform | platform_connections, platform_dispatches; claim trước provider I/O và giữ kết quả từng attempt |
| customer | customers, customer_notes |
| conversation | conversations, messages, conversation_outbox |
| product | products, variants |
| order | orders, order_items, inventory_movements |
| service thực hiện mutation | request_idempotency qua helper chung, ghi cùng transaction nghiệp vụ |
| ai | ai_faqs, ai_config, ai_jobs, ai_actions; context/quyền hội thoại và outbox gửi vẫn do conversation-service sở hữu |
| webhook | webhook_receipts, webhook_outbox |
| realtime | realtime_outbox: service nghiệp vụ ghi cùng transaction; realtime-service chỉ dispatch/sent marker |

Dashboard chỉ đọc. Realtime chuyển sự kiện. Tất cả model/migration tập trung `backend/shared/db/`; service thông thường ghi bảng của mình, không tạo bảng độc lập lúc startup. Migration duy nhất chạy trước service, kiểm tra upgrade trên DB rỗng và DB có seed.

**Ngoại lệ V1:** order-service được khóa/cập nhật `variants.stock` và ghi `inventory_movements` trong cùng unit of work MySQL với orders/items; product-service vẫn sở hữu catalog và điều chỉnh kho thủ công. Cả hai phải khóa cùng hàng variant, kiểm tra expected_version khi chỉnh kho thủ công và tăng variant.version mỗi khi stock đổi. Không dùng chuỗi “HTTP trừ kho → ghi đơn” thiếu tính nguyên tử.

Ràng buộc tối thiểu:

- Customer UNIQUE `(platform, platform_account_id, platform_user_id)`; conversation UNIQUE `(platform, platform_account_id, platform_chat_id)`; message UNIQUE `(platform, platform_account_id, platform_msg_id)` cho incoming có ID. Thêm account ID/platform vào model message nếu chưa có.
- FK order/customer/conversation nhất quán: conversation phải thuộc customer được chỉ định; không cho đổi customer của đơn.
- Product/variant `deleted_at`; order `created_by=AI|SELLER`, `version>=1`; conversation và variant `version>=1`; tất cả tổng/stock/quantity có check constraint và kiểm tra ứng dụng.
- `inventory_movements` UNIQUE `(order_id, movement_type)` với `DEDUCT`/`RESTORE`; ghi chi tiết từng variant qua movement items hoặc unique thêm variant ID theo schema đã chọn, vẫn bảo đảm một movement batch mỗi lần chuyển trạng thái.
- Idempotency UNIQUE `(actor_id, operation, key)`; lưu hash canonical body, resource ID và response đủ replay, TTL tối thiểu 24 giờ. Webhook receipt UNIQUE `(platform, account_id, event_id)` lưu bền vững; Redis chỉ là cache.
- Outbox có ID duy nhất, trạng thái pending/sent, số lần thử và thời điểm thử lại. Không xóa dữ liệu nhận thành công khi queue/provider lỗi.

## 4. Đơn hàng và tồn kho

| Từ → đến | Tác động |
| --- | --- |
| tạo → PENDING | Snapshot tên/giá từ DB; kiểm tra product active, variant hợp lệ, đủ số lượng hiện tại; không giữ/trừ kho |
| PENDING → CONFIRMED | Lock order và các variant; kiểm tra stock>=quantity; trừ stock, ghi DEDUCT, tăng version |
| PENDING → CANCELLED | Không biến động kho |
| CONFIRMED → SHIPPING | Không biến động kho |
| SHIPPING → COMPLETED | Không biến động kho |
| CONFIRMED/SHIPPING → CANCELLED | Hoàn đúng lượng đã trừ, ghi RESTORE một lần |

Các chuyển khác trả `409 INVALID_TRANSITION`. Đơn `COMPLETED`/`CANCELLED` kết thúc. Không có API xóa đơn; hủy bằng PATCH status. Lặp lại request cùng idempotency key trả response cũ; key mới với version cũ trả `409 VERSION_CONFLICT`.

Tạo/sửa/xác nhận/hủy: lock order (nếu có), lock variant theo thứ tự UUID tăng dần; kiểm tra version rồi ghi toàn bộ trong transaction. Riêng mutation từ AI phải khóa conversation và kiểm expected_generation trước lock order, theo thứ tự conversation → order → variants. Deadlock retry hữu hạn với cùng key, không lặp side effect bên ngoài. Thiếu kho trả `409 INSUFFICIENT_STOCK`, rollback cả đơn lẫn kho. Hai đơn chờ có thể cùng tham chiếu hàng cuối; chỉ một đơn xác nhận thành công.

Order-service khóa các product theo UUID trước khi khóa variant, cùng thứ tự với cập nhật catalog.
Xác nhận kiểm biến thể còn bán. Hủy lấy lượng hoàn từ các dòng DEDUCT, kể cả biến thể
đã xóa mềm sau xác nhận. Cache idempotency ghi cùng transaction và giữ response ít nhất 24 giờ.

Chỉ sửa nội dung khi `PENDING`, yêu cầu `expected_version`. Khi thay items: merge variant trùng, dùng giá snapshot cho variant đã có, giá catalog hiện tại cho variant mới; không tự đổi giá dòng cũ khi chỉ sửa địa chỉ/số lượng. AI cập nhật qua order-service, không ghi SQL theo output model. Sửa đơn và publish event sau commit. Gửi tóm tắt khách sau khi cập nhật thành công; gửi lỗi không rollback đơn đã commit.

## 5. Tin nhắn, webhook và realtime

- Nhận webhook: xác minh chữ ký trên raw body → ghi receipt + payload cần thiết + outbox bền vững trong transaction → ACK. DB không lưu được trả 503 để provider retry; payload không hợp lệ trả 400, chữ ký sai 403. Không ACK chỉ vì đã set Redis key.
- Receipt trùng không tạo message/task/đơn mới. Worker outbox upsert customer/conversation/message idempotently; lưu message incoming là `SENT`, rồi schedule AI nếu `AI_HANDLING`. Không gọi LLM trong request webhook.
- Outgoing POST tạo message `SENDING`; chỉ `SENT` sau provider xác nhận nhận yêu cầu, không đồng nghĩa khách đã đọc. Provider reject → `FAILED`; không mất text. Retry dùng cùng message ID qua endpoint retry, không tạo bubble khác.
- Timeout kết quả gửi không rõ: không tự retry mù gây gửi trùng; reconcile theo khả năng provider, hoặc thông báo chưa xác định và cho người bán xử lý. Không cam kết exactly-once delivery bên ngoài khi provider không hỗ trợ idempotency.
- Sự kiện phát sau commit. Redis Pub/Sub không lưu lịch sử; reconnect phải tải lại API. Dedupe theo event ID/message ID. Sự kiện không thay thế DB.
- RT-01 dùng migration `0005_realtime_outbox`, tách khỏi outbox gửi nền tảng.
  `sent_at=null` là pending; lỗi Redis tăng số lần thử và hẹn lại sau 5 giây.
  Subscribe/resubscribe phát `realtime:resync` để bù tín hiệu đã mất; không replay lịch sử.

## 6. AI và tiếp quản

Incoming message và `ai_jobs` được commit cùng transaction. ai-service poll hàng bền vững bằng
`FOR UPDATE SKIP LOCKED` + lease; unique incoming-message ID dedupe task. Tin khách mới hoặc
đổi quyền AI tăng `ai_generation`; thao tác chỉ đánh dấu đã đọc không tăng generation. Worker
có thể chạy model ngoài lock, nhưng trước từng side effect phải kiểm lại `AI_HANDLING` và
generation dưới row lock; takeover làm mất quyền các job cũ. Không giữ DB lock khi gọi Gemini.

Gemini nhận tối đa 20 tin gần nhất, trạng thái thu thập đơn, catalog active, đơn PENDING liên
quan và FAQ đang bật; không gửi token/secret nền tảng. Output JSON có schema và được Pydantic
kiểm lại. FAQ trả lời nguyên văn từ DB. Backend tự lấy giá/tên/tồn kho hiện tại, không tin giá,
trạng thái, xác nhận hay số tài khoản do model trả. Tạo đơn chỉ sau khi khách xác nhận bản tóm
tắt bằng tin nhắn kế tiếp; chỉ tạo/sửa `PENDING`, không giữ kho. Order-service khóa conversation,
kiểm message nguồn, generation, deadline, quyền sở hữu đơn và version trong transaction.

Action và reply được ghi bền vững; retry cùng action ID khôi phục kết quả đã commit, không nhân
đơn/tin. Outbox AI mang generation/action ID và kiểm trạng thái trước khi đánh dấu dispatch.
Takeover trước claim ngăn gửi; request provider đã được claim và bắt đầu trước takeover không
thể thu hồi. `needs_human`, lỗi parse/provider, deadline 30 giây từ lúc nhận hoặc unknown intent
chuyển `NEEDS_SELLER`, không gửi output lỗi. Timeout thu thập 1–72 giờ (mặc định 24) reset
context, đặt `status=NEW`, không tạo đơn; generation tăng để timer/job cũ mất hiệu lực.

Với retry kỹ thuật, deadline 30 giây không được đặt lại. Không log prompt, PII hay response
provider đầy đủ. Candidate model, structured output và giới hạn tài khoản phải được xác minh
bằng smoke riêng; test với fixture/provider mock không được ghi là Gemini live.

## 7. Phiên đăng nhập và cấu hình

Browser nhiều tab: cookie mutations được serialize bằng Web Locks khi có hỗ trợ;
single-flight vẫn áp dụng trong từng tab. Logout thành công phát tín hiệu invalidation
qua BroadcastChannel để xóa session memory/cache ở tab cùng origin, không phát token.
Tab focus lại gọi `/me` để kiểm phiên đã bị revoke. RT-01 xóa socket cùng session;
server kiểm revoke/hết hạn khi phát và bằng guard mỗi giây, không gia hạn idle bằng guard.

D-15 (2026-11-05): các quy tắc cookie/Origin dưới đây là contract **browser** hiện có.
Client React Native dùng cùng bất biến dữ liệu/transaction; auth native chưa được định nghĩa
trong OpenAPI. MOB-02 phải chốt secure storage, refresh rotation, phiên theo thiết bị và phạm vi
logout/revoke trước code; không tự bỏ Origin check web hoặc trả refresh token ở endpoint web.
Phương án đề xuất và các quyết định còn mở ở [mobile-plan](mobile-plan.md).

RS256; private key chỉ auth-service đọc, public key dùng verify. Claims `sub`, `sid`, `jti`, `iat`, `exp`, issuer/audience được kiểm tra. Access 900 giây, refresh tối đa 604800 giây, idle 86400 giây. Redis lưu hash refresh và session TTL; refresh rotation nguyên tử. Logout revoke sid và blacklist jti hiện tại, đóng socket; token cũ không còn truy cập dữ liệu dù chưa hết exp. Auth/blacklist storage lỗi thì fail closed 503, không bypass.

Refresh cookie `sc_refresh`, HttpOnly, SameSite=Lax, Path `/api/v1/auth`; Secure=true trên HTTPS, dev localhost HTTP được cấu hình false. Access chỉ trong memory, không localStorage. UI khởi động gọi refresh; request credentials được cấu hình cùng allowlist CORS cụ thể. Auth endpoints dùng cookie kiểm tra Origin allowlist; GET không thay đổi phiên nghiệp vụ. Refresh/logout không cần access còn hạn. Không trả refresh token trong JSON. Không log password, token, private key hoặc toàn bộ payload chứa thông tin khách.

Chỉ một người bán: khởi tạo bằng CLI seed đọc env, hash mật khẩu, không có register công khai, không tạo lại tài khoản/mật khẩu khi restart. Seed idempotent; dữ liệu demo chỉ ở local/test, không tự gửi tin đến khách thật.

Bổ sung kỹ thuật 2026-11-09 (AUTH-01): dùng `users.name`/migration `0002_user_name` đã có trên remote (backfill `Chủ shop`). Seed đọc `SEED_SELLER_NAME` mặc định `Seller`, tên dài 1–100 ký tự; không đổi người bán đã tồn tại. Seed mới dùng Argon2id, verifier tương thích bcrypt cũ; không trim password. Redis giữ `uid`, hash refresh, `last_seen`, thời điểm hết hạn tuyệt đối; chỉ hoạt động đã xác thực cập nhật idle. Refresh không kéo dài quá 7 ngày kể từ login; replay refresh đã dùng trả 401 mà không thay secret hiện tại. Các timeout/RS256 là hằng số baseline, cấu hình giá trị khác bị từ chối.
