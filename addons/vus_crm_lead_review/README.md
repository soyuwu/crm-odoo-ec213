# VUS CRM Lead Review PDF

Addon Odoo **17 Community**, LGPL-3, phụ thuộc `vus_crm_lead_quality`. Tạo phiếu đánh giá chất lượng lead và xuất PDF tiếng Việt theo mẫu nền tối, điểm nhấn xanh. Không cần Studio, JavaScript hoặc gói pip bổ sung; dùng QWeb và wkhtmltopdf có trong image Odoo.

## Model và tiêu chí

Model nghiệp vụ mới: **`vus.crm.lead.review`** — Phiếu đánh giá chất lượng Lead.

Sau khi cài module, bật chế độ nhà phát triển và vào **Cài đặt → Kỹ thuật → Cấu trúc cơ sở dữ liệu → Models**, tìm `vus.crm.lead.review`. Model Python được đăng ký trong `ir.model` với `state = base`, không phải `manual` như model tạo động bằng Studio/UI. Có thể xem danh sách field tại đó; thay đổi cấu trúc model này bằng code và upgrade module.

Các field tự định nghĩa gồm `name`, `lead_id`, `reviewer_id`, `company_id`, `state`, `reviewed_at`, `lead_name`, `reviewer_name`, `source_name`, `quality_score`, `score_explanation`, `duplicate_count`, `duplicate_reason`, `notes`. `lead_id` là **Many2one tới `crm.lead`**; model có form view, list/tree view và search view. Báo cáo được đăng ký bằng `ir.actions.report` loại `qweb-pdf`.

**Giới hạn đối chiếu rubric:** đáp ứng các chức năng model/field/Many2one/form/list/PDF. Không đáp ứng nguyên văn yêu cầu “tạo bằng Studio”, vì đây là addon Python/XML. Cần giảng viên chấp nhận phương án thay thế trên Community; không trình bày module này như sản phẩm đã tạo bằng Studio.

## Cài đặt

Sau backup và build/recreate web theo hướng dẫn production ở thư mục gốc: Apps → Update Apps List → bỏ bộ lọc Apps-only nếu cần → **VUS CRM Lead Review PDF** → Install. Dependency Lead Quality được cài cùng nếu chưa có; không tự tạo nguồn, tag, lead hoặc người dùng.

Cài bằng CLI trong khung bảo trì, khi web đã dừng:

```bash
sudo docker compose run --rm --no-deps -T web odoo -c /etc/odoo/odoo.conf -d vus_odoo -i vus_crm_lead_review --without-demo=all --workers=0 --stop-after-init --no-http
```

Sau khi lệnh thành công, bật lại web theo hướng dẫn gốc. Với module đã cài, dùng `-u vus_crm_lead_review`. Không chạy bảo trì CLI song song với web đang dùng cùng database.

## Sử dụng

Trường Công ty tự điền theo công ty của lead; với lead dùng chung, lấy công ty đang chọn của người tạo phiếu. Bản `17.0.1.0.1` sửa lỗi form báo “Trường không hợp lệ: Công ty” cho tài khoản có quyền đa công ty: giá trị được điền ngay trên form trước khi lưu. Server vẫn tự xác định công ty khi tạo, không nhận giá trị công ty do RPC/import ghi đè. Khi cập nhật từ `17.0.1.0.0`, upgrade `vus_crm_lead_review`, tải lại trình duyệt và mở lại form mới.

1. Mở lead/cơ hội → **Tạo phiếu đánh giá**, hoặc CRM → **Phiếu đánh giá Lead** → Mới và chọn lead.
2. Nhập ghi chú, lưu. Mã phiếu tự sinh `LQR-0001`, `LQR-0002`…; người đánh giá là tài khoản tạo phiếu. Sequence có thể có khoảng trống khi giao dịch bị hủy.
3. Ở trạng thái Nháp có thể sửa ghi chú và bấm **Cập nhật từ lead** để lấy lại điểm/nguồn/kết quả trùng theo quyền hiện tại.
4. Bấm **Hoàn tất đánh giá**: tính lại thông tin, ghi thời điểm/người xác nhận và khóa nội dung phiếu.
5. Bấm **In PDF**, hoặc menu In → Phiếu đánh giá chất lượng Lead. Có thể in nhiều phiếu đã hoàn tất cùng lúc. Bản PDF A4 ngang có mã phiếu, lead, người đánh giá, nguồn, điểm, kết quả trùng và ghi chú như mẫu.

Phiếu hoàn tất giữ nguyên giá trị tại lúc đánh giá, dù điểm hoặc nguồn của lead thay đổi sau đó. Muốn đánh giá lại, tạo phiếu mới hoặc nhân bản phiếu thành bản nháp. Không tự trừ điểm vì trùng; kết quả “không phát hiện trùng” chỉ đúng trong phạm vi bản ghi người đánh giá đọc được lúc đó.

Nếu lead bị xóa hoặc được CRM merge vào lead khác, liên kết cũ trở thành rỗng nhưng phiếu vẫn giữ tên lead và dữ liệu đã ghi nhận. Module không chặn merge/xóa lead và không tự chuyển phiếu sang lead đích. Phiếu nháp mất lead phải được thay bằng phiếu mới từ lead còn tồn tại.

## Quyền và dữ liệu

Nhân viên CRM chỉ thấy phiếu của mình; quản lý CRM thấy phiếu trong các công ty được phép. Khi lead còn tồn tại, quyền đọc lead và các record rule CRM (kể cả tùy chỉnh) tiếp tục áp dụng cho tìm kiếm, đọc trực tiếp và xuất PDF. Khi lead không còn tồn tại, quyền người đánh giá/quản lý và công ty bảo vệ lịch sử phiếu. Phiếu hoàn tất chỉ quản lý CRM được xóa.

Thông tin ghi nhận không cho ghi đè qua RPC/import để giả mạo điểm hoặc trạng thái; chỉ cho chọn lead và ghi chú khi tạo. Lead không đổi sau khi tạo phiếu. PDF không được cache dưới dạng attachment dùng chung, luôn kiểm tra quyền khi in. Ghi chú được QWeb escape; không chạy HTML do người dùng nhập.

Model báo cáo `report.vus_crm_lead_review.report_lead_review` là AbstractModel phục vụ render, không tạo thêm bảng nghiệp vụ. Addon không sửa probability, stage, phân công hoặc endpoint WordPress.
