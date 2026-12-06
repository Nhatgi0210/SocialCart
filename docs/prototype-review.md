# P4.5 — Kế hoạch và trạng thái review prototype

Cập nhật: **2026-12-06** (bổ sung từ baseline 2026-10-19). **Chưa nghiệm thu prototype.** Không tự chuyển design brief từ Draft sang Approved.

- Lượt kiểm tra UX-01 ngày 2026-12-06 đã khởi chạy prototype tĩnh tại `http://127.0.0.1:5500/` nhưng công cụ trình duyệt (`browser` subagent / Chrome DevTools) **BLOCKED** do Chrome trên máy chưa bật remote debugging (`DevToolsActivePort` không tồn tại tại `C:\Users\ASUS\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`).
- Đối với ứng dụng React chính thức (`frontend/`), luồng responsive 390px và bàn phím/focus cơ bản trên Inbox, Products, Orders, Settings đã được kiểm ở các lượt trước (2026-11-11, 2026-11-14, 2026-11-17, 2026-11-18); trang Dashboard mới (`DASH-01`) đã kiểm qua Vitest/Testing Library (`DashboardPage.test.tsx`), chưa kiểm visual trình duyệt thực tế.

## Phạm vi và chuẩn đối chiếu

[Design brief](product-design-brief.md), [Concept B](product-design.md), `prototype/`. Luồng SocialCart: login → inbox/lọc → conversation → AI response/handoff → trả lời/retry → tạo đơn → empty/error. Không dùng checklist Kanban/ticket từ template cũ. Prototype không chứng minh JWT, DB, transaction tồn kho hoặc tích hợp nền tảng.

| Check | Cách kiểm tra / kết quả mong đợi | Trạng thái (2026-12-06) |
| --- | --- | --- |
| Login | Sai/thiếu input có lỗi; Enter không submit đôi; loading rõ | BLOCKED (Chrome DevToolsActivePort) |
| Inbox | Sort, badge FB/Zalo, chưa đọc, filter và no-result đúng brief | BLOCKED (Chrome DevToolsActivePort) |
| Chat | Phân biệt CUSTOMER/AI/SELLER; typing biến mất sau success/failure | BLOCKED (Chrome DevToolsActivePort) |
| Handoff | Cảnh báo rõ; toggle AI và reply đúng trạng thái | BLOCKED (Chrome DevToolsActivePort) |
| Tạo đơn | Modal giữa màn hình; required/stock; liên kết đơn-hội thoại | BLOCKED (Chrome DevToolsActivePort) |
| Recovery | Text giữ lại khi gửi lỗi; retry rõ; disconnect disable input | BLOCKED (Chrome DevToolsActivePort) |
| Keyboard | Tab order, focus ring, Enter/Space, Escape, focus trap/return | BLOCKED (Chrome DevToolsActivePort) |
| Narrow | 320/375/768px; back chat, drawer và modal không mất control | BLOCKED (Chrome DevToolsActivePort) |
| Reduced motion | Bật prefers-reduced-motion; thông tin giữ nguyên, dừng animation | BLOCKED (Chrome DevToolsActivePort) |
| Accessibility | Labels, live region, contrast đo được và touch target | BLOCKED (Chrome DevToolsActivePort) |

Mỗi issue ghi: ID, bước tái hiện, screenshot/viewport/browser, kỳ vọng so với quan sát, ảnh hưởng, correction nhỏ nhất, trạng thái xử lý. Người dùng review correction và rủi ro còn lại trước khi coi prototype là accepted reference. Đây là gate đã có trong quy trình P4.5, không phải phê duyệt mới cho công việc tài liệu.

Điểm lệch tài liệu đã xử lý: collection timeout phải reset về NEW và AI sẵn sàng theo PRD, không gộp với lỗi AI chuyển người bán. Landing sản phẩm cuối là Dashboard theo AC-29, còn prototype tập trung Inbox. Chưa kết luận prototype đã đúng hai điểm này cho đến khi kiểm tra runtime.
