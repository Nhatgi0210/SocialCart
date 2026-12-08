# P4.5 — Kế hoạch và trạng thái review prototype

Cập nhật: **2026-12-07** (bổ sung kiểm tra runtime Chromium cho baseline 2026-10-19). **Design brief vẫn ở trạng thái chờ người dùng nghiệm thu cuối (không tự động đánh dấu Approved).**

- Đã chạy kiểm tra runtime thực tế trên headless Chromium (`chromium-1254` qua `playwright-core`) tại `http://127.0.0.1:5500/` qua kịch bản `.cache/ux01-audit.js`.
- Phát hiện và sửa 4 lỗi nhỏ trong `prototype/`:
  1. `UX-LOGIN-01`: nhấn `Enter` trong lúc nút đăng nhập đang loading gây submit lần 2 (`submitCountWhileLoading = 2`) → chặn submit trùng khi `#btn-login` đang disabled.
  2. `UX-INBOX-01`: nút lọc nền tảng/trạng thái không cập nhật `aria-pressed` khi bấm → đồng bộ `aria-pressed="true"/"false"`.
  3. `UX-ORDER-01`: mở modal tạo đơn lần 2 nút `#btn-submit-order` vẫn bị disable ở nhãn `"Đang tạo đơn…"` và `trapFocus` cộng dồn listener → reset trạng thái nút khi mở lại/hoàn tất và chỉ gắn 1 listener lọc phần tử đang hiển thị.
  4. `UX-NARROW-01`: ở màn hình hẹp `<= 768px`, `.sidebar` che nút quay lại `#btn-back` khi đổi kích thước cửa sổ và nút lọc có chiều cao nhỏ (`26px`) → nâng `z-index: 20` cho `.chat-area.visible`, đồng bộ `resize`, đặt `min-height: 36px` cho `.filter-btn` trên mobile.
- Sau khi sửa, chạy lại `.cache/ux01-audit.js`: `issues: []`, không tràn ngang ở `1440x900`, `768x1024`, `375x812`, `320x568`; mobile round-trip `Back` hoạt động; `prefers-reduced-motion: reduce` giảm transition xuống `1e-05s`; `0` input thiếu label.

## Phạm vi và chuẩn đối chiếu

[Design brief](product-design-brief.md), [Concept B](product-design.md), `prototype/`. Luồng SocialCart: login → inbox/lọc → conversation → AI response/handoff → trả lời/retry → tạo đơn → empty/error. Prototype không chứng minh JWT, DB, transaction tồn kho hoặc tích hợp nền tảng.

| Check | Cách kiểm tra / kết quả mong đợi | Trạng thái (2026-12-07) |
| --- | --- | --- |
| Login | Sai/thiếu input có lỗi; Enter không submit đôi; loading rõ | PASS (FIXED `UX-LOGIN-01`) |
| Inbox | Sort, badge FB/Zalo, chưa đọc, filter và no-result đúng brief | PASS (FIXED `UX-INBOX-01`) |
| Chat | Phân biệt CUSTOMER/AI/SELLER; typing biến mất sau success/failure | PASS |
| Handoff | Cảnh báo rõ; toggle AI và reply đúng trạng thái | PASS |
| Tạo đơn | Modal giữa màn hình; required/stock; liên kết đơn-hội thoại | PASS (FIXED `UX-ORDER-01`) |
| Recovery | Text giữ lại khi gửi lỗi; retry rõ; disconnect banner trong DOM | PASS (simulated/prototype controls) |
| Keyboard | Tab order, Enter/Space, Escape, focus trap/return về `#btn-create-order` | PASS |
| Narrow | 320/375/768px không tràn ngang; nút quay về hoạt động (ghi chú: `.info-panel` prototype ẩn ở `<= 768px`; ứng dụng React có nút `Thông tin khách`) | PASS (FIXED `UX-NARROW-01`, có giới hạn `.info-panel` ở prototype) |
| Reduced motion | Bật `prefers-reduced-motion`; thông tin giữ nguyên, giảm animation/transition | PASS |
| Accessibility | 17 live regions, 0 input thiếu label, mobile filter touch target `>= 36px` | PASS |

Các lỗi trong `prototype/` đã được sửa nhỏ gọn; người dùng quyết định chấp nhận prototype / design brief làm bản tham chiếu cuối cùng.
