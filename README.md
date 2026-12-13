# VUS CRM Lead Quality — Odoo 17 Community

Repository triển khai hai addon Odoo 17 Community: **Lead Quality** phát hiện lead có khả năng trùng/chấm điểm theo khóa học và nguồn; **Lead Review PDF** lưu phiếu đánh giá và xuất PDF tiếng Việt. Không cần thêm thư viện pip hoặc Studio.

## Cấu trúc production

```text
addons/vus_crm_lead_quality/   # Code addon, tài liệu chức năng và license
addons/vus_crm_lead_review/    # Model phiếu đánh giá, form/list và QWeb PDF
config/odoo.config.example    # Cấu hình mẫu, không có mật khẩu thật
dockerfile                   # Image Odoo + dependency khai báo
docker-compose.yml           # Service web/db và các mount hiện có
requirements-extra.txt       # Hiện chưa cần package bổ sung
.dockerignore
.gitignore
```

Các file `config/odoo.conf`, `odoo_pg_pass` và thư mục `data/postgres` là dữ liệu local của server, không commit lên Git. Giữ nguyên chúng khi pull code.

## Triển khai trên EC2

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

Để dùng phiếu PDF, cài thêm **VUS CRM Lead Review PDF** (phụ thuộc Lead Quality). Sau khi cài, vào **CRM → Phiếu đánh giá Lead**, hoặc mở lead → **Tạo phiếu đánh giá**. Hoàn tất đánh giá rồi bấm **In PDF**. Model mới `vus.crm.lead.review` xuất hiện trong **Cài đặt → Kỹ thuật → Cấu trúc cơ sở dữ liệu → Models** khi bật chế độ nhà phát triển.

Giữ nguyên Compose project, thư mục checkout và mounts để tiếp tục dùng database/filestore hiện tại. Không dùng `down -v`, xóa `data/postgres` hoặc `git clean -fdx`.

- [Hướng dẫn Git, Dockerfile và CLI deployment](GIT_DEPLOYMENT.md)
- [Checklist tương thích, backup và rollback](DEPLOYMENT_CHECKLIST.md)
- [Mapping điểm, cấu hình và giới hạn chức năng](addons/vus_crm_lead_quality/README.md)
- [Phiếu đánh giá, PDF và lưu ý tiêu chí Studio](addons/vus_crm_lead_review/README.md)

Code được mount từ `./addons` vào `/mnt/extra-addons`; cấu hình Odoo cần có đường dẫn này trong `addons_path`. Nguồn và tag khóa học phải được gán rõ ràng. Alias production đã xác nhận: **Website = WordPress (45 điểm)**, **Walk-in = nhập tay (30 điểm)**, **Kids/Teens = khóa khác (15 điểm)**. IELTS 6.0 Intensive + Website = **100 Hot**; + Walk-in = **85 Hot**. Không tự tạo hoặc đổi tên tag/source hiện có.
