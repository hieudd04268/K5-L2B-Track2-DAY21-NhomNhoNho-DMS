# Day 21 · DMS — nhóm g03 (NhomNhoNho)

Phiên bản: **CVAT 2.82.0, dms_lab 1.1.0, guideline dms-lab-v1.1**, manifest `1cd8a9d3deb2`.

## Lệnh chạy lại

Chạy từ gốc repo, sau khi giải nén gói nhóm `day21-g03` vào `data/` và đặt các ZIP vào `exports/`.

```powershell
python -m dms_lab preflight --cvat on

# Lần 1 (data engineer gom 6 ZIP của A, B, C)
python scripts/sanitize_exports.py exports/before
python -m dms_lab normalize --input exports/before --out work/before
python -m dms_lab check --input work/before --out reports/before

# Sau khi sửa trên CVAT (mỗi annotator export vào thư mục mới)
python -m dms_lab export --out exports/after
python scripts/sanitize_exports.py exports/after
python -m dms_lab normalize --input exports/after --out work/after
python -m dms_lab check --input work/after --out reports/after

# Overlap c1 (người gán độc lập)
python -m dms_lab export --replica 2 --out exports/overlap
python scripts/sanitize_exports.py exports/overlap
# bản r2 state là export theo job 15: cần dòng "g03,g03-c1,state,15,15,,2,1cd8a9d3deb2"
# trong data/manifests/assignments.csv (bản đã dùng: submission/manifest/assignments.csv)
python -m dms_lab normalize --input exports/overlap --out work/overlap
python -m dms_lab compare --ref work/after --pred work/overlap --intersect --out qc/agreement.json

# Quyết định QC và phiếu QC
python -m dms_lab qc --input qc/qc_input_after.yaml --before qc/qc_input_before.yaml --out qc/qc_summary.json
python -m dms_lab qc --form-template qc/qc_form.csv
```

`scripts/sanitize_exports.py` xoá `username`, `email`, `first_name`, `last_name` trong `annotations.xml` và giữ nguyên
task, frame, nhãn. Có thể kiểm lại bằng `python scripts/sanitize_exports.py --check submission/exports`.

## Trạng thái bài nộp

| Phần | Trạng thái |
|---|---|
| `exports/before`, `exports/after` | Đủ 6 ZIP mỗi lượt, đã làm sạch thông tin tài khoản. |
| `normalized/` | Từ `exports/after`, không còn clip thiếu. |
| `qc/before`, `qc/after` | 12 flag (10 error) → 3 flag (0 error, 3 review). |
| `qc/review_log.csv` | 16 dòng: 10 `fixed`, 3 `false_positive`, 1 `confirmed` (face_uid c2), 2 `unresolved` (gaze c1, head c2). |
| `qc/qc_form.csv` | 51/54 mục đã điền; còn A7 của 3 ảnh LaPa. |
| `qc/agreement.json`, `qc/disagreements.csv` | c1 vs c1-r2: state agreement 1,0; event tIoU 1,0; landmark 113/113 điểm so được trong dung sai, 37 điểm f28 lệch group ở bản r2 (phân xử: giữ bản A). Bản r2 state là export theo job, nên ánh xạ job 15 ghi trong `manifest/assignments.csv`. |
| `qc/qc_summary.json` | Trước: Rework (batch), lỗi group hệ thống. Sau: Rework (batch), tầng box face 33 % do `face_uid` c2 chưa sửa. |

## Đóng góp

| Thành viên | Vai | Đóng góp |
|---|---|---|
| Đinh Đức Hiếu | Annotator A, data engineer | Gán c1 (state + landmark), gom ZIP cả nhóm, làm sạch ZIP, chạy `normalize`/`check`, viết review log và phiếu QC. |
| Lê Duy Bảo | Annotator B | Gán c2, sửa thiếu `driver_id`, bỏ đoạn `phone_event` thừa 180..479, gom group landmark c2. |
| Ngô Xuân Tùng | Annotator C | Gán c3, gom group landmark c3, gán `mattrai` bị tay che ở f178 là occluded + hand. |
| Doãn Phương Thảo | Annotator độc lập | Gán độc lập c1 (`-r2`: video + 3 ảnh tổng hợp), cập nhật state/event và landmark bản `-r2`. |
