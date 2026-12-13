# Triển khai qua Git với Dockerfile

Addon nằm tại `addons/vus_crm_lead_quality`, dùng mount `./addons:/mnt/extra-addons` có sẵn trên EC2. Khi pull code, Odoo đọc addon từ thư mục này; không cần thêm mount hoặc giải nén ZIP.

`dockerfile` kế thừa `odoo:17.0`, cài các gói khai báo trong `requirements-extra.txt`, rồi chạy bằng user `odoo`. Dependency thêm được cài vào `/opt/odoo-extra-python` và đưa vào `PYTHONPATH`; không thay trực tiếp các file package do hệ điều hành quản lý. Dependency mới vẫn có thể xung đột phiên bản với Odoo, nên cần pin và kiểm thử.

**Addon này không cần thêm gói pip.** `requirements-extra.txt` hiện chỉ có chú thích. Không thêm các thư viện đoán từ tên lỗi; xác định package thực tế, phiên bản tương thích và ghi vào file khi cần. `.dockerignore` chỉ cho Dockerfile và requirements vào build context, tránh gửi config, secret, dữ liệu PostgreSQL hay backup vào build.

Service `web` dùng `build: {context: ., dockerfile: dockerfile}` và image riêng `vus-odoo:17.0-local`. Service `db`, `PGDATA`, bind mount dữ liệu, named volume filestore, tên container, mạng mặc định và secret mounts được giữ nguyên. Không thêm `name:`/`-p` mới vào production.

## Dữ liệu có mất khi rebuild không?

Rebuild/recreate container web giữ các mount. Trong cấu hình hiện tại:

| Dữ liệu | Nơi lưu bền vững |
|---|---|
| Database | `./data/postgres`, mount vào `/var/lib/postgresql/data/pgdata` |
| Filestore/attachments và session | Named volume `odoo-web-data`, mount vào `/var/lib/odoo` |
| Addon | `./addons` trên EC2 |
| Config, mật khẩu | File local không commit: `config/odoo.conf`, `odoo_pg_pass` |

Điều kiện: tiếp tục dùng cùng checkout `~/crm-odoo-ec213`, cùng Compose project thực tế và cùng mounts. Nếu trước đây khởi chạy với `-p` hoặc `COMPOSE_PROJECT_NAME`, phải tiếp tục dùng chính giá trị đó. Đổi tên thư mục/project có thể tạo volume mới, làm filestore trông như mất dù volume cũ vẫn tồn tại. `container_name` không quyết định tên volume.

Không chạy `docker compose down -v`, xóa volume, xóa `data/postgres`, hoặc `git clean -fdx`. Lệnh clean đó có thể xóa cả dữ liệu và secret bị Git ignore. Git pull bình thường không xóa file local đã được ignore, nhưng phải kiểm tra rằng secret chưa từng được track. Không đổi PostgreSQL major trong đợt triển khai này.

Rebuild image và thay đổi schema khi Install/Upgrade addon là hai việc khác nhau. Backup đồng bộ database + filestore/config/code vẫn cần trước cài hoặc nâng cấp; xem `DEPLOYMENT_CHECKLIST.md`. Hướng dẫn này không thực hiện thao tác nào trên EC2.

## Chuẩn bị và push từ máy phát triển

Kiểm tra Git không track secret/dữ liệu (lệnh chỉ in tên file, không in nội dung):

```bash
git ls-files -- config/odoo.conf odoo_pg_pass data/postgres
git status --short
```

Nếu lệnh đầu in đường dẫn bí mật/dữ liệu, xử lý việc untrack trước khi push. Nếu secret từng bị đưa lên remote, cần đổi secret và xử lý lịch sử theo quy trình của nhóm. `.gitignore` hiện đã loại các đường dẫn này, nhưng không tự untrack file được commit trước đó.

Review diff, commit và push code theo branch hiện tại. Không commit `.env`, database hoặc cấu hình chứa mật khẩu. Không cần đổi code addon thành file ZIP để deploy qua Git; commit thư mục `addons/vus_crm_lead_quality`.

## Sau khi pull trên EC2

Chạy trong checkout production hiện tại, giữ nguyên project đã dùng:

```bash
cd ~/crm-odoo-ec213
git pull --ff-only
docker compose config --quiet
docker compose build web
```

Build image trong lúc Odoo cũ vẫn hoạt động. Nếu build lỗi, dừng xử lý tại đó, container đang chạy chưa bị thay. Không dùng `--pull` để vô tình nâng patch Odoo trong cùng một thay đổi; nếu muốn khóa base image tuyệt đối, xác minh digest của image production rồi pin digest tương ứng. Tag `odoo:17.0` có thể thay đổi theo thời gian.

Sau khi có backup và vào khung bảo trì, có hai cách cài. Chọn **một** cách:

### Cách A: cài bằng Apps

```bash
docker compose up -d --no-deps --force-recreate web
docker compose logs --tail=100 web
```

Bật chế độ nhà phát triển → Apps → Update Apps List → bỏ bộ lọc Apps-only nếu cần → tìm VUS CRM Lead Quality → Install. Đợt sau khi module đã cài, chọn Upgrade thay vì Install. `--force-recreate` bảo đảm Odoo nạp lại code bind-mounted kể cả khi Docker build dùng cache và image không đổi. Chỉ service web được tạo lại; PostgreSQL vẫn chạy.

### Cách B: cài bằng CLI trong bảo trì

```bash
docker compose stop web
docker compose run --rm --no-deps -T web odoo -c /etc/odoo/odoo.conf -d vus_odoo -i vus_crm_lead_quality --without-demo=all --workers=0 --stop-after-init --no-http
```

Chỉ khi lệnh trên thành công mới chạy:

```bash
docker compose up -d --no-deps --force-recreate web
docker compose logs --tail=100 web
```

Thay `-i` bằng `-u` khi nâng cấp module đã cài. Không chạy test suite trên `vus_odoo`; không chạy maintenance CLI cùng lúc với Odoo web/worker dùng cùng database. Nếu lệnh cài/upgrade lỗi, lưu phần lỗi và xử lý/rollback trước khi mở lại dịch vụ.

`docker compose up -d` không tự Install/Upgrade module. Thay file Python cần nạp lại process; thay XML/field/schema cần module upgrade theo hướng dẫn trên. Thay mapping hằng số còn cần migration recompute như tài liệu addon đã ghi.

Kiểm tra sau triển khai: lead cũ, ảnh/file đính kèm, người dùng/quyền, intake WordPress, điểm 100/85 và action possible duplicates.

Tham chiếu: [Docker Compose up bảo toàn mounted volumes](https://docs.docker.com/reference/cli/docker/compose/up/), [down --volumes xóa named volumes](https://docs.docker.com/reference/cli/docker/compose/down/), [pip --target](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-t).
