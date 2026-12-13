# VUS CRM Lead Quality — Odoo 17 Community

Repository triển khai addon phát hiện lead có khả năng trùng và chấm điểm ưu tiên theo khóa học/nguồn. Addon kế thừa `crm.lead`, chỉ phụ thuộc CRM chuẩn, không cần thêm thư viện pip.

## Cấu trúc production

```text
addons/vus_crm_lead_quality/   # Code addon, tài liệu chức năng và license
config/odoo.config.example    # Cấu hình mẫu, không có mật khẩu thật
dockerfile                   # Image Odoo + dependency khai báo
docker-compose.yml           # Service web/db và các mount hiện có
requirements-extra.txt       # Hiện chưa cần package bổ sung
.dockerignore
.gitignore
```

Các file `config/odoo.conf`, `odoo_pg_pass` và thư mục `data/postgres` là dữ liệu local của server, không commit lên Git. Giữ nguyên chúng khi pull code.

## Triển khai trên EC2

Trong checkout production hiện tại:

```bash
cd ~/crm-odoo-ec213
git pull --ff-only
docker compose config --quiet
docker compose build web
```

Sau khi sao lưu database + filestore/config và vào khung bảo trì:

```bash
docker compose up -d --no-deps --force-recreate web
docker compose logs --tail=100 web
```

Vào Odoo: bật chế độ nhà phát triển → Apps → Update Apps List → tìm **VUS CRM Lead Quality** → **Install** lần đầu, **Upgrade** ở lần cập nhật sau. `up -d` không tự cài/nâng cấp module.

Giữ nguyên Compose project, thư mục checkout và mounts để tiếp tục dùng database/filestore hiện tại. Không dùng `down -v`, xóa `data/postgres` hoặc `git clean -fdx`.

- [Hướng dẫn Git, Dockerfile và CLI deployment](GIT_DEPLOYMENT.md)
- [Checklist tương thích, backup và rollback](DEPLOYMENT_CHECKLIST.md)
- [Mapping điểm, cấu hình và giới hạn chức năng](addons/vus_crm_lead_quality/README.md)

Code được mount từ `./addons` vào `/mnt/extra-addons`; cấu hình Odoo cần có đường dẫn này trong `addons_path`. Nguồn WordPress/Manual và tag khóa học phải được gán rõ ràng. IELTS 6.0 Intensive + WordPress = **100 Hot**; + Manual = **85 Hot**.
