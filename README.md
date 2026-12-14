# VUS CRM Lead Quality — Odoo 17 Community

Repository triển khai hai addon Odoo 17 Community: **Lead Quality** phát hiện lead có khả năng trùng/chấm điểm và đặt lịch thi; **Exam Confirmation PDF** xuất phiếu xác nhận hẹn lịch thi thử bằng tiếng Việt, thay thế phiếu đánh giá cũ. Không cần thêm thư viện pip hoặc Studio.

## Cấu trúc production

```text
addons/vus_crm_lead_quality/   # Code addon, tài liệu chức năng và license
addons/vus_crm_lead_review/    # Phiếu hẹn thi thử trắng/đỏ, logo VUS và vùng ký tên
config/odoo.config.example    # Cấu hình mẫu, không có mật khẩu thật
dockerfile                   # Image Odoo + dependency khai báo
docker-compose.yml           # Service web/db và các mount hiện có
requirements-extra.txt       # Hiện chưa cần package bổ sung
.dockerignore
.gitignore
```

Các file `config/odoo.conf`, `odoo_pg_pass` và thư mục `data/postgres` là dữ liệu local của server, không commit lên Git. Giữ nguyên chúng khi pull code.

## Triển khai trên EC2

Với đợt cập nhật addon này, dùng [scripts/deploy-safe.sh](scripts/deploy-safe.sh) theo [hướng dẫn triển khai an toàn](scripts/README.md). Script sao lưu trước khi cập nhật code và nâng cấp cả hai module; không cần rebuild image. Hướng dẫn thủ công bên dưới dành cho thay đổi cần build image.

Sau khi sao lưu database + filestore/config/code, trong khung bảo trì tại checkout production hiện tại:

```bash
cd ~/crm-odoo-ec213
git pull --ff-only
sudo docker compose config --quiet
sudo docker compose stop web
free -h
sudo docker compose build web
```

Production có ít RAM khả dụng; chỉ build khi đã giải phóng đủ RAM bằng cách dừng web. Khi build thành công:

```bash
sudo docker compose up -d --no-deps --force-recreate web
sudo docker compose logs --tail=100 web
```

Vào Odoo: bật chế độ nhà phát triển → Apps → Update Apps List → tìm **VUS CRM Lead Quality** → **Install** lần đầu, **Upgrade** ở lần cập nhật sau. `up -d` không tự cài/nâng cấp module.

Để dùng phiếu PDF, cài **VUS CRM Exam Confirmation PDF** (tên kỹ thuật vẫn là `vus_crm_lead_review`, phụ thuộc Lead Quality). Vào **CRM → Phiếu hẹn thi thử**, mở lịch, bổ sung thông tin học viên/khách hàng/cơ sở và bấm **In phiếu hẹn thi thử**. Khi chuyển từ phiên bản phiếu đánh giá cũ, nâng cấp cả `vus_crm_lead_quality,vus_crm_lead_review`; dữ liệu đánh giá cũ được giữ chỉ đọc, menu và báo cáo chuyển sang phiếu hẹn mới.

Giữ nguyên Compose project, thư mục checkout và mounts để tiếp tục dùng database/filestore hiện tại. Không dùng `down -v`, xóa `data/postgres` hoặc `git clean -fdx`.

- [Hướng dẫn Git, Dockerfile và CLI deployment](GIT_DEPLOYMENT.md)
- [Checklist tương thích, backup và rollback](DEPLOYMENT_CHECKLIST.md)
- [Mapping điểm, cấu hình và giới hạn chức năng](addons/vus_crm_lead_quality/README.md)
- [Phiếu hẹn thi thử, PDF và hướng dẫn nâng cấp](addons/vus_crm_lead_review/README.md)

Code được mount từ `./addons` vào `/mnt/extra-addons`; cấu hình Odoo cần có đường dẫn này trong `addons_path`. Nguồn và tag khóa học phải được gán rõ ràng. Alias production đã xác nhận: **Website = WordPress (45 điểm)**, **Walk-in = nhập tay (30 điểm)**, **Kids/Teens = khóa khác (15 điểm)**. IELTS 6.0 Intensive + Website = **100 Hot**; + Walk-in = **85 Hot**. Không tự tạo hoặc đổi tên tag/source hiện có.
