# Triển khai qua Git với Dockerfile

Đợt cập nhật addon hiện tại có [script Bash cập nhật kèm backup](scripts/README.md), theo luồng: dừng web → backup → `git pull --ff-only` → nâng cấp cả hai module → mở web → xem log. Copy script vào `/tmp` trên EC2 và chạy **trước khi pull code**. Script dành cho cập nhật addon; các hướng dẫn build thủ công bên dưới dùng khi thực sự cần thay image/dependency.

Hai addon nằm tại `addons/vus_crm_lead_quality` và `addons/vus_crm_lead_review`, dùng mount `./addons:/mnt/extra-addons` có sẵn trên EC2. Khi pull code, Odoo đọc addon từ thư mục này; không cần thêm mount hoặc giải nén ZIP. Exam Confirmation PDF (tên kỹ thuật vẫn là `vus_crm_lead_review`) phụ thuộc Lead Quality và in phiếu hẹn thi thử từ lịch thi.

`dockerfile` kế thừa `odoo:17.0`, cài các gói khai báo trong `requirements-extra.txt`, rồi chạy bằng user `odoo`. Dependency thêm được cài vào `/opt/odoo-extra-python` và đưa vào `PYTHONPATH`; không thay trực tiếp các file package do hệ điều hành quản lý. Dependency mới vẫn có thể xung đột phiên bản với Odoo, nên cần pin và kiểm thử.

**Addon này không cần thêm gói pip.** `requirements-extra.txt` hiện chỉ có chú thích. Không thêm các thư viện đoán từ tên lỗi; xác định package thực tế, phiên bản tương thích và ghi vào file khi cần. `.dockerignore` chỉ cho Dockerfile và requirements vào build context, tránh gửi config, secret, dữ liệu PostgreSQL hay backup vào build.

Service `web` dùng `build: {context: ., dockerfile: dockerfile}` và image riêng `vus-odoo:17.0-local`. Service `db`, `PGDATA`, bind mount dữ liệu, named volume filestore, tên container, mạng mặc định và secret mounts được giữ nguyên. Không thêm `name:`/`-p` mới vào production.

Audit production đã xác nhận project `crm-odoo-ec213`, Odoo `17.0-20260908`, PostgreSQL `15.20`, CPU `aarch64`, và `addons_path` có `/mnt/extra-addons`. Tài khoản `ubuntu` cần `sudo` để truy cập Docker. Máy có khoảng 1.8 GiB RAM, chỉ 181 MiB khả dụng tại thời điểm audit và chưa có swap: dùng khung bảo trì, dừng riêng Odoo trước khi build/cài và kiểm tra lại RAM. Không chạy đồng thời Odoo web với tiến trình cài module.

Chủ hệ thống đã xác nhận mapping production: Website tương ứng WordPress (45 điểm), Walk-in tương ứng nhập tay (30 điểm), Kids và Teens thuộc nhóm khóa khác (15 điểm). Code dùng alias tên chính xác, không hard-code ID hoặc đổi tên master data. High Priority không phải tag khóa học và không cộng điểm; các nguồn khác ngoài mapping vẫn nhận 0 điểm nguồn. Bản audit chưa có module này nên lần cài đầu sẽ tính các field mới cho lead hiện có. Nếu module đã được cài trước khi thay mapping, cần migration/recompute rõ ràng cho điểm lưu sẵn.

## Dữ liệu có mất khi rebuild không?

Rebuild/recreate container web giữ các mount. Trong cấu hình hiện tại:

| Dữ liệu | Nơi lưu bền vững |
|---|---|
| Database | `./data/postgres`, mount vào `/var/lib/postgresql/data/pgdata` |
| Filestore/attachments và session | Named volume `odoo-web-data`, mount vào `/var/lib/odoo`, nếu `data_dir` thực tế nằm trong mount này (kiểm tra bên dưới) |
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

## Backup trước lần cài đầu hoặc nâng cấp

Backup không phải điều kiện kỹ thuật để Docker rebuild. Tuy nhiên, Install/Upgrade addon thay đổi schema và dữ liệu tính toán trong database, nên cần bản phục hồi trước khi thực hiện trên dữ liệu thật. `pg_dump` sao lưu database; filestore chứa file đính kèm cần được giữ cùng thời điểm. Chỉ sao lưu PostgreSQL là chưa đủ cho Odoo.

Kết quả kiểm tra production ngày 13/12/2026: `data_dir=/var/lib/odoo/.local/share/Odoo`, filestore của `vus_odoo` là `/var/lib/odoo/.local/share/Odoo/filestore/vus_odoo`, `exists=True`. Thư mục này nằm trong named volume đang mount tại `/var/lib/odoo`. Lỗi backup trước đó do dùng sai đường dẫn `/var/lib/odoo/filestore/vus_odoo`; không cần sửa `data_dir` hoặc di chuyển dữ liệu. Khối dưới vẫn đọc cấu hình thực tế để tránh phụ thuộc vào đường dẫn cố định.

Trong khung bảo trì, chạy khối sau **trước khi pull code**. Khối lệnh dừng riêng Odoo, giữ PostgreSQL chạy và dừng ngay nếu một bước lỗi. Odoo vẫn dừng khi khối kết thúc để tiếp tục triển khai; người dùng và tích hợp sẽ tạm thời không gọi được API Odoo trong thời gian này.

```bash
(
  set -e
  cd ~/crm-odoo-ec213
  umask 077
  backup_dir="$PWD/backups/before-lead-quality-$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$backup_dir"

  odoo_image_id=$(sudo docker inspect odoo-web --format '{{.Image}}')
  filestore_path=$(sudo docker run --rm -i --pull=never --network none \
    --volumes-from odoo-web:ro --entrypoint python3 "$odoo_image_id" - <<'PY'
import os
from odoo.tools.config import configmanager
config = configmanager('/etc/odoo/odoo.conf')
path = config.filestore('vus_odoo')
if not os.path.isdir(path):
    raise SystemExit('Filestore directory not found: ' + path)
print(path)
PY
  )
  printf '%s\n' "$filestore_path" > "$backup_dir/filestore-path.txt"

  sudo docker compose stop web
  sudo docker exec odoo-db pg_dump -U odoo -d vus_odoo -Fc > "$backup_dir/vus_odoo.dump"
  test -s "$backup_dir/vus_odoo.dump"
  sudo docker cp "odoo-web:$filestore_path" "$backup_dir/filestore"
  sudo tar -czf "$backup_dir/config-addons.tar.gz" config addons docker-compose.yml dockerfile odoo_pg_pass
  if [ -f requirements-extra.txt ]; then
    cp requirements-extra.txt "$backup_dir/requirements-extra.txt"
  fi
  git rev-parse HEAD > "$backup_dir/git-commit.txt"
  sudo docker inspect odoo-web --format '{{.Image}}' > "$backup_dir/odoo-image-id.txt"
  sudo docker exec -i odoo-db pg_restore --list < "$backup_dir/vus_odoo.dump" > "$backup_dir/dump-contents.txt"
  printf 'Backup saved: %s\n' "$backup_dir"
)
```

Kiểm tra danh mục dump chỉ xác nhận archive đọc được, không thay thế cho thử restore trên môi trường riêng. Giữ một bản sao backup ở nơi riêng an toàn; không commit hoặc gửi file backup vì chứa dữ liệu và secret. Nếu một bước báo lỗi, chưa pull/cài/upgrade và cần mở lại dịch vụ thì dùng `sudo docker compose start web` từ checkout hiện tại, rồi xử lý backup trước.

Lệnh xác định filestore dùng đúng image của container hiện tại và các mount ở chế độ chỉ đọc, không khởi động Odoo hoặc kết nối database. Cách đọc cấu hình này áp dụng cho command đã audit: `odoo -c /etc/odoo/odoo.conf`, không override user hoặc `data_dir` qua CLI. Odoo đặt filestore tại `<data_dir>/filestore/<database>`; không giả định luôn là `/var/lib/odoo/filestore`. Nếu không tìm thấy thư mục, dừng triển khai để xác minh đường dẫn và nơi lưu attachment, không tạo thư mục rỗng để bỏ qua lỗi. Nếu đường dẫn nằm ngoài `/var/lib/odoo`, cần kiểm tra mount chứa dữ liệu trước khi recreate container. Không đổi `data_dir` chỉ để khớp lệnh backup. Nếu đã mở lại web sau backup lỗi, chạy lại toàn bộ backup để database và filestore cùng thời điểm dừng ghi.

## Sau khi pull trên EC2

Sao lưu đồng bộ database + filestore/config/code trước. Trong khung bảo trì, chạy tại checkout production hiện tại, giữ nguyên project đã dùng:

```bash
cd ~/crm-odoo-ec213
umask 022
git pull --ff-only
sudo docker compose config --quiet
sudo docker compose stop web
free -h
sudo docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}'
sudo docker compose build web
```

Chỉ dùng `umask 077` trong subshell backup chứa dữ liệu/secret. Khi pull mã nguồn dùng `umask 022`: production đã gặp thư mục addon `700`, file `600` do pull dưới `umask 077`, khiến user `odoo` không đọc được module dù container vẫn chạy. Đổi umask không sửa quyền file đã tồn tại. Nếu gặp đúng trường hợp này, sửa quyền riêng hai addon (không áp dụng cho config, secret, database hoặc backups):

```bash
find addons/vus_crm_lead_quality addons/vus_crm_lead_review \
  -type d -exec chmod 755 {} +
find addons/vus_crm_lead_quality addons/vus_crm_lead_review \
  -type f -exec chmod 644 {} +
```

Chỉ build khi RAM khả dụng đã đủ sau khi dừng web; nếu vẫn sát giới hạn, cần giải quyết tài nguyên trước. Nếu build lỗi, chưa cài/nâng cấp module thì container web cũ vẫn còn để khôi phục bằng `sudo docker compose start web` sau khi kiểm tra code/config tương thích. Không dùng `--pull` để vô tình nâng patch Odoo trong cùng một thay đổi; nếu muốn khóa base image tuyệt đối, xác minh digest của image production rồi pin digest tương ứng. Tag `odoo:17.0` có thể thay đổi theo thời gian.

Sau khi có backup và vào khung bảo trì, có hai cách cài. Chọn **một** cách:

### Cách A: cài bằng Apps

```bash
sudo docker compose up -d --no-deps --force-recreate web
sudo docker compose logs --tail=100 web
```

Bật chế độ nhà phát triển → Apps → Update Apps List → bỏ bộ lọc Apps-only nếu cần → tìm VUS CRM Lead Quality → Install. Đợt sau khi module đã cài, chọn Upgrade thay vì Install. `--force-recreate` bảo đảm Odoo nạp lại code bind-mounted kể cả khi Docker build dùng cache và image không đổi. Chỉ service web được tạo lại; PostgreSQL vẫn chạy.

### Cách B: cài bằng CLI trong bảo trì

```bash
sudo docker compose stop web
sudo docker compose run --rm --no-deps -T web odoo -c /etc/odoo/odoo.conf -d vus_odoo -i vus_crm_lead_quality --without-demo=all --workers=0 --stop-after-init --no-http
```

Sau khi lệnh trên thành công, kiểm tra database đã ghi nhận module trước khi mở web; chỉ exit code của lệnh Odoo chưa đủ xác nhận cài đặt:

```bash
sudo docker exec odoo-db psql -X -U odoo -d vus_odoo -c \
  "SELECT name, state FROM ir_module_module WHERE name IN ('vus_crm_lead_quality', 'vus_crm_lead_review');"
```

Module vừa cài phải có `state = installed`; khi cài Exam Confirmation PDF phải có đủ hai dòng `installed`. Nếu thiếu module hoặc trạng thái khác, xử lý lỗi trước. Khi trạng thái đã đúng mới chạy:

```bash
sudo docker compose up -d --no-deps --force-recreate web
sudo docker compose logs --tail=100 web
```

Thay `-i` bằng `-u` khi nâng cấp module đã cài. Không chạy test suite trên `vus_odoo`; không chạy maintenance CLI cùng lúc với Odoo web/worker dùng cùng database. Nếu lệnh cài/upgrade lỗi, lưu phần lỗi và xử lý/rollback trước khi mở lại dịch vụ.

Nếu cần cài module phiếu/PDF, dùng `-i vus_crm_lead_review` trong lệnh maintenance trên, hoặc cài **VUS CRM Exam Confirmation PDF** qua Apps. Dependency sẽ cài Lead Quality nếu chưa có. Khi nâng cấp từ phiếu đánh giá cũ, dùng `-u vus_crm_lead_quality,vus_crm_lead_review` cho cả hai module đã cài. Phiếu đánh giá cũ được giữ chỉ đọc; menu và báo cáo chuyển sang **Phiếu hẹn thi thử**. Kiểm tra logo, giờ Việt Nam, quyền truy cập và vùng ký tên trên PDF theo README của addon.

`docker compose up -d` không tự Install/Upgrade module. Thay file Python cần nạp lại process; thay XML/field/schema cần module upgrade theo hướng dẫn trên. Thay mapping hằng số còn cần migration recompute như tài liệu addon đã ghi.

Kiểm tra sau triển khai: lead cũ, ảnh/file đính kèm, người dùng/quyền, intake WordPress, điểm 100/85 và action possible duplicates.

Tham chiếu: [Docker Compose up bảo toàn mounted volumes](https://docs.docker.com/reference/cli/docker/compose/up/), [down --volumes xóa named volumes](https://docs.docker.com/reference/cli/docker/compose/down/), [pip --target](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-t).
