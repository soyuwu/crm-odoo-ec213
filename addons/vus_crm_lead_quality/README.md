# VUS CRM Lead Quality

Odoo Community 17 addon, version 17.0.2.0.0, LGPL-3. Dependencies: `crm`, `product`. Copyright 2026 VUS CRM Group 09. See LICENSE and COPYING.

Extends `crm.lead` and `crm.stage`, and adds `vus.crm.exam.booking` with CRM-scoped access. Detects possible duplicates, assigns deterministic business priority and books entrance/mock exams on opportunities. No scheduled job, JavaScript or external Python dependency. Does not replace predictive probability, assignment or the standard manual Merge action. Never merges, deletes or archives leads automatically.

## Đặt lịch kiểm tra đầu vào / Thi thử

Sau khi cập nhật code, **Upgrade VUS CRM Lead Quality** để tạo model, quyền và giao diện mới. Lần đầu cài/nâng cấp lên phiên bản này, stage hiện có mang tên gốc chính xác **Đặt lịch kiểm tra đầu vào** được gán loại **Kiểm tra đầu vào** nếu chưa có cấu hình. Không tự tạo stage. Các lần nâng cấp sau giữ nguyên cấu hình quản trị viên.

Nếu stage được tạo sau khi nâng cấp, tên khác hoặc chỉ bản dịch có tên này: **CRM → Cấu hình → Giai đoạn → chọn stage → Loại lịch thi = Kiểm tra đầu vào**. Với stage thi thử, chọn **Thi thử**. Để trống để ẩn nút. Cấu hình theo từng stage nên vẫn hoạt động sau khi đổi tên, và hỗ trợ các stage riêng của từng đội bán hàng.

1. Chuyển lead thành **Cơ hội**, rồi chuyển sang stage đã cấu hình.
2. Bấm **Đặt lịch kiểm tra đầu vào** hoặc **Đặt lịch thi thử** trên đầu form cơ hội.
3. Chọn **Khóa học / Sản phẩm**, **Bắt đầu**, **Kết thúc**; tùy chọn địa điểm/link thi và ghi chú. Bấm **Lưu**. Hủy/đóng form mà không lưu sẽ không tạo lịch.
4. Xem lịch ở tab **Lịch kiểm tra / Thi thử**, nút **Lịch thi**, hoặc menu **CRM → Lịch kiểm tra / Thi thử**. Menu hỗ trợ lịch tuần và danh sách; mở lịch để đổi giờ hoặc cập nhật **Đã thi / Đã hủy**. Lịch vẫn xem/sửa được khi cơ hội chuyển stage khác.

Khóa học dùng sản phẩm `product.product` đang hoạt động, có thể bán và thuộc cùng công ty với cơ hội hoặc dùng chung. Cần tạo sản phẩm trước bằng tài khoản có quyền quản lý sản phẩm; các CRM tag chấm điểm không tự chuyển thành sản phẩm. Ngày giờ hiển thị theo múi giờ người dùng Odoo; nên đặt **Asia/Ho_Chi_Minh** cho nhân viên tại Việt Nam.

Lịch mới chỉ được tạo cho cơ hội đang hoạt động tại stage có loại thi tương ứng. Máy chủ kiểm tra lại stage lúc lưu, yêu cầu giờ bắt đầu trong tương lai và giờ kết thúc sau giờ bắt đầu. Nhân viên chỉ xem lịch của cơ hội mình được đọc và chỉ tạo/sửa khi được sửa cơ hội; quyền tùy chỉnh và nhiều công ty vẫn áp dụng. Nhân viên hủy bằng trạng thái, quản lý CRM mới có quyền xóa lịch. Cơ hội và loại thi của lịch đã lưu không được đổi; hãy hủy và tạo lịch mới khi cần đổi loại thi.

Đây là lịch thi riêng trong CRM, chọn ngày giờ trực tiếp; chưa có danh sách ca thi có sẵn, sức chứa phòng/giám thị, kiểm tra trùng giờ hay đồng bộ sang `calendar.event`. Không gửi thư mời hoặc email tự động. Một cơ hội có thể có nhiều lịch. Gộp cơ hội bằng chức năng CRM chuẩn chuyển lịch về cơ hội được giữ lại, có kiểm tra quyền và công ty. Xóa trực tiếp cơ hội sẽ xóa các lịch phụ thuộc.

### Kiểm tra trên database thử nghiệm

Chạy bộ kiểm tra Odoo trên database riêng có các addon này trong addons path:

```bash
odoo -d vus_exam_test -i vus_crm_lead_quality --test-enable --test-tags /vus_crm_lead_quality --stop-after-init
```

Bộ kiểm tra gồm tạo qua form, lịch sử sau đổi stage/gộp cơ hội, lead/stage không hợp lệ, form cũ sau đổi stage, thi thử, thời gian sai, sản phẩm khác công ty, quyền theo cơ hội/quy tắc tùy chỉnh và đổi/hủy lịch. Kiểm tra thêm giao diện thật: kéo cơ hội qua stage ở Kanban rồi mở form; nút chỉ hiện đúng stage, popup chọn sản phẩm/giờ thi, múi giờ, lịch tuần và danh sách. Trên bản sao database cũ, nâng cấp bằng `-u vus_crm_lead_quality` và xác nhận các chức năng chấm điểm, trùng lead, phiếu PDF vẫn hoạt động.

## Install and upgrade

1. Back up the target database, matching filestore, config and current addon versions. Validate restoration. Production deployment requires separate approval.
2. Deploy the `addons/vus_crm_lead_quality` folder through the repository's Git workflow. It is mounted into `/mnt/extra-addons`, which must be included in `addons_path`. Do not change unrelated containers, volumes or networks.
3. Apps → Update Apps List → remove Apps-only filter → VUS CRM Lead Quality → Install. For a later release, use Upgrade. If using maintenance CLI, stop all Odoo web/workers on that database first; leave PostgreSQL running.
4. Enable Leads through CRM settings for the demo/priority queue if necessary. Reuse existing CRM Tags and UTM Sources; installation creates no business master data.
5. Test ordinary salesperson and manager access, multi-company rules, current WordPress intake and score examples before production acceptance.

For rollback, restore compatible code/config and, when needed, the synchronized pre-change database and filestore. If returning to a system without the addon, restore its pre-install database before removing the code. Do not use uninstall or volume deletion as the default rollback.

## Scoring and configuration

Trim/casefold exact aliases are defined in `models/lead_quality_rules.py`. Matching uses canonical base (`en_US`) names so translated UI labels do not change scores:

| Course tag | Points |
|---|---:|
| IELTS 6.0 Intensive | 55 |
| IELTS; IELTS Foundation; IELTS Preparation | 40 |
| TOEIC; English Communication | 25 |
| Other Course; Khóa học khác; Kids; Teens | 15 |
| Missing/unlisted | 0 |

| UTM Source | Points |
|---|---:|
| WordPress; Website | 45 |
| Manual; Nhập tay; Walk-in | 30 |
| Missing/unlisted | 0 |

Take the highest mapped course, add source points and clamp to 0–100. Hot ≥80, Warm ≥50, otherwise Cold. IELTS 6.0 Intensive + WordPress = **100 Hot**; + Manual = **85 Hot**. IELTS + Manual = 70 Warm; Other Course + Manual = 45 Cold. Priority is a business rule, not a conversion probability.

Select source explicitly in CRM's marketing fields. Existing WordPress payloads must set the correct `source_id` and course `tag_ids`. There is no source inference from creator/name, no default Manual and no endpoint change. The production owner confirmed Website is exclusively WordPress intake, Walk-in is manual entry, and Kids/Teens are other courses. These are exact name aliases; database IDs are not hard-coded. Existing sources Facebook Ads, Zalo Ads, Google Ads, Referral and chatgpt.com remain unmapped (0 source points); High Priority is not a course tag (0 course points).

Stored scores update on ORM create/write/import and relation/name changes for tags and sources. Changing constants alone requires an explicit recompute migration for existing leads; a module upgrade alone may not recalculate them. Stored normalization/scoring use normal Odoo stored-field recompute privileges, reading only their own inputs. Duplicate searches never elevate rights.

## Duplicates and interface

Email: one bare ASCII address with dotted domain, trimmed and casefolded. Plus tags and dots are preserved. Display names, multiple addresses and invalid syntax are ignored. VN mobile: 10 digits starting 03/05/07/08/09, including 84/+84 variants, normalize to +84. Common separators are removed. Explicit non-VN + numbers accept 8–15 digits structurally. VN landlines, extensions, ambiguous foreign local numbers and suffix matching are unsupported.

Match email OR either phone/mobile key; ignore blanks, exclude self and inactive candidates, and count distinct IDs. Active opportunities are included. A company-specific lead matches its company or shared records; a shared lead matches allowed companies or shared records. CRM ACLs and record rules apply to the starting lead and all candidates.

The Lead Quality form area shows score components, explanation and matching field types. Possible duplicates opens a fresh candidate search. A parent's number may be shared by multiple students: verify before using native Merge. Results are non-stored; refresh after another lead changes. Counts can remain cached within one ORM transaction; the button always searches again.

CRM → VUS Priority Leads shows active leads ordered by score descending, creation time ascending, then ID ascending. Hot/Warm/Cold filters are available in lead search. Standard CRM list ordering is preserved outside this queue. Duplicate fields are not requested in large lists; there is no global duplicate filter. Hot's 15-minute message is guidance, not an SLA timer.

## Deployment validation

No demo/master data is loaded by this addon automatically. Validate the intended configuration on staging: Intensive + Website scores 100 Hot, Intensive + Walk-in scores 85 Hot, IELTS + Website scores 85 Hot, IELTS + Walk-in scores 70 Warm, Kids/Teens + Website score 60 Warm, and Kids/Teens + Walk-in score 45 Cold. The audited production tag list does not yet include IELTS 6.0 Intensive; create that tag through normal CRM configuration only if the course is actually offered. Check equivalent email and phone/mobile formats, salesperson/manager access, queue ordering, tier filters, and the existing WordPress intake. Native Probability stays separate.

Known deployment checks: actual production image/architecture, mounts, custom fields/views, CRM security rules, source/tag inventory, backups and capacity must be verified by the administrator. No production deployment is included. Assignment round-robin, SLA enforcement, fuzzy matching, historical score audit and A4.9.2 dashboard are outside scope.
