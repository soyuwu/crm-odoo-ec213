# VUS CRM Exam Confirmation PDF

Odoo 17 Community, version **17.0.2.0.0**, LGPL-3. Technical module name remains `vus_crm_lead_review`; dependency: `vus_crm_lead_quality`.

## Chức năng mới

Thay phiếu đánh giá Lead bằng **Phiếu xác nhận hẹn lịch thi thử**, in trực tiếp từ `vus.crm.exam.booking`. Mẫu A4 dọc, nền trắng, nhấn đỏ, logo VUS chính thức, phần khách hàng ký tay/ghi họ tên/ngày xác nhận ở cuối. Không chấm điểm, không in điểm Quality, kết quả trùng hoặc ghi chú nội bộ.

Nội dung phiếu: mã lịch dạng `TT-000123`, tên học viên, ngày sinh, tên khách hàng/phụ huynh/người đại diện, điện thoại, email, khóa học/sản phẩm, cơ sở, địa chỉ/phòng thi/link thi, giờ bắt đầu và kết thúc kèm ngày, thời lượng, múi giờ buổi thi, tư vấn viên, điện thoại hỗ trợ, hướng dẫn dự thi và thông tin đơn vị tổ chức.

## Sử dụng

1. CRM → Cấu hình → Giai đoạn: đặt **Loại lịch thi = Thi thử** cho stage dùng đặt lịch thi thử.
2. Mở cơ hội ở stage đó → **Đặt lịch thi thử**, chọn sản phẩm và thời gian.
3. Điền **Thông tin trên phiếu hẹn**, **Cơ sở tổ chức** và **Địa điểm / Link thi**. Tên, điện thoại và email được gợi ý từ liên hệ của cơ hội; kiểm tra và sửa tên học viên riêng nếu người liên hệ là phụ huynh. Tên cơ hội không được tự dùng làm tên người.
4. Điền **Hướng dẫn trên phiếu hẹn** nếu muốn in hướng dẫn cho khách. **Ghi chú** hiện có là ghi chú nội bộ và không được in.
5. Lưu rồi bấm **In phiếu hẹn thi thử** hoặc menu In → **Phiếu xác nhận hẹn lịch thi thử**. Cũng có thể vào **CRM → Phiếu hẹn thi thử**, hoặc nút **Phiếu hẹn thi thử** trên cơ hội để mở lịch cần in.
6. Khách hàng ký tay vào bản in. Chức năng này không thu chữ ký điện tử và không tự đánh dấu khách hàng đã ký.

Bắt buộc trước khi in: tên học viên, người liên hệ, điện thoại, cơ sở và địa điểm/link thi. Email và ngày sinh chưa có sẽ hiển thị **Chưa cung cấp**. Chỉ in lịch loại **Thi thử**, trạng thái **Đã đặt lịch**, thuộc cơ hội đang hoạt động. Lịch kiểm tra đầu vào, đã hủy hoặc đã thi không xuất phiếu này. Quy tắc được kiểm tra cả khi gọi URL báo cáo trực tiếp.

Giờ trên phiếu sử dụng **Múi giờ buổi thi** (mặc định `Asia/Ho_Chi_Minh`), không thay đổi theo múi giờ của người bấm in. Các ô thời gian của Odoo vẫn hiển thị theo múi giờ người dùng; nhân viên tại Việt Nam nên dùng múi giờ Việt Nam. Lịch cũ trước khi nâng cấp cần bổ sung thông tin khách hàng/cơ sở trên form trước khi in.

PDF lấy dữ liệu hiện tại của lịch; không lưu bản chốt riêng hoặc cache attachment. Khi đổi lịch, in lại và xin khách xác nhận lại. Mã lịch giữ nguyên. Các bản đã tải/in không tự cập nhật. Phiếu thường nằm trên một trang A4; nội dung hướng dẫn hoặc địa điểm quá dài có thể làm tăng số trang, phần chữ ký được giữ thành một khối.

## Nâng cấp từ Lead Review PDF

Giữ nguyên thư mục/tên kỹ thuật `vus_crm_lead_review`. Không uninstall để chuyển đổi. Sao lưu theo quy trình triển khai của repository, cập nhật code rồi nâng cấp **cả hai module** trên database thử nghiệm trước:

```bash
odoo -d <database> -u vus_crm_lead_quality,vus_crm_lead_review --stop-after-init
```

Trong Apps, tên hiển thị mới là **VUS CRM Exam Confirmation PDF**. Khi chạy CLI trên server thật, dùng config/addons path và quy trình dừng worker trong tài liệu triển khai của repository.

Menu/nút/báo cáo đánh giá cũ được thay thế. Các bản ghi `vus.crm.lead.review` cũ được giữ ở dạng lưu trữ, chỉ đọc, không biến thành lịch thi và không có nút tạo/in đánh giá nữa. Giữ nguyên dữ liệu để tránh mất lịch sử khi upgrade. Quyền đọc lịch sử vẫn theo người tạo/quản lý, công ty và cơ hội liên kết. Lịch thi và PDF mới dùng quyền của lịch/cơ hội, không dùng quyền sở hữu phiếu đánh giá cũ.

## Logo và kiểm thử

Logo được giữ nguyên từ [website VUS](https://vus.edu.vn/), tải vào module từ [SVG chính thức](https://vus.edu.vn/webroot/css/images/logo.svg). PDF nhúng dữ liệu logo từ file local, không phụ thuộc Internet khi in. Nguồn và ghi chú bản quyền ở `static/src/img/README.md`.

```bash
odoo -d vus_exam_confirmation_test -i vus_crm_lead_review --test-enable --test-tags /vus_crm_lead_review,/vus_crm_lead_quality --stop-after-init
```

Bộ test kiểm tra form gợi ý, dữ liệu HTML báo cáo/logo, không lộ ghi chú nội bộ, escape HTML, đổi lịch, chuyển ngày theo múi giờ, dữ liệu bắt buộc, lịch sai loại/đã hủy, quyền người bán hàng và thay thế action/menu cũ. Cần kiểm tra thêm upgrade trên bản sao database đã có phiếu cũ và PDF thực tế bằng wkhtmltopdf của Odoo: dấu tiếng Việt, logo, nội dung dài, nhiều phiếu và vùng ký tên. Kiểm tra phiếu cũ không bị xóa và CRM Quality vẫn chấm điểm như trước.
