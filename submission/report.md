# Báo cáo Day 21 DMS - nhóm g03

Nhóm dùng CVAT 2.82.0, dms_lab 1.1.0, guideline dms-lab-v1.1. Dữ liệu gồm 3 clip tổng hợp dài 16 s (480 frame,
30 fps) và 12 ảnh landmark (9 ảnh tổng hợp, 3 ảnh thật LaPa).

## 1. Số liệu trước và sau khi sửa

| | Lần 1 (`qc/before`) | Sau sửa (`qc/after`) |
|---|---:|---:|
| Tổng flag | 12 | 3 |
| blocker / error / review | 0 / 10 / 2 | 0 / 0 / 3 |
| `BAD_GROUP` | 8 | 0 |
| `MISSING_DRIVER` | 1 | 0 |
| `EVENT_STATE_CONFLICT` | 1 | 0 |
| `EVENT_DURATION` (review) | 2 | 2 |
| `VISIBILITY_MIN` (review) | 0 | 1 |

Flag `VISIBILITY_MIN` ở c3 chỉ hiện ra sau khi sửa. Lý do là ở lần 1 các skeleton c3 chưa được Group với box face nên
tool chưa đếm điểm visible theo mặt được.

Tỉ lệ lỗi đã xác nhận, tính riêng từng tầng (`qc/qc_summary.json`):

| Tầng | Mẫu số | Lần 1 | Sau sửa |
|---|---:|---:|---:|
| A_state_frames (frame) | 1440 | 480 (33,3 %) | 0 |
| A_landmark_points (điểm) | 600 | 400 (66,7 %), lỗi hệ thống | 0 |
| A_landmark_faces (box face) | 12 | 8 (66,7 %), lỗi hệ thống | 4 (33,3 %) |
| B_events (event) | 6 / 5 | 1 (16,7 %) | 0 |

Cách nhóm đếm:
- Frame state lỗi: frame có ít nhất 1 lỗi đã xác nhận. Ở lần 1, c2 thiếu `driver_id` cả 480 frame (trong đó đoạn
  180..479 còn sai `phone_event`) nên con số 480 chủ yếu do một lỗi thuộc tính track.
- Điểm landmark lỗi: điểm thuộc skeleton không cùng group với box face (8 mặt x 50 điểm).
- Box face lỗi: box có `group_id=0` hoặc `face_uid` rỗng.

Quyết định: lần 1 là Rework (batch) vì lỗi group lặp lại ở cả c2 và c3. Sau sửa vẫn Rework (batch) vì tầng box face còn
4/12 (c2 chưa điền `face_uid`), ba tầng kia đã về 0. Nếu điền xong `face_uid` c2 thì mọi tầng dưới 5 % và sẽ là Release.

## 2. Ca khó và cách xử lý

**c2: event điện thoại bị kéo quá dài.** Lần 1 `phone_event=true` từ frame 180 đến hết clip, trong khi `gaze` lúc đó
không phải `phone`. Theo mục 4.2, event phải dựa trên `gaze=phone` liên tục. Sau khi sửa chỉ còn event 99..128 (30
frame, vừa đủ 1 s), đúng đoạn tài xế nhìn điện thoại.

**c1 và c3: nhắm mắt ở cuối clip.** `eyes_closed` 466..479 (14 frame) và 472..479 (8 frame) chưa đủ 16 frame nhưng bị
cắt bởi cuối clip. Nhóm giữ `true` + `partial_event`, tool ghi `pending` và không tính là positive, nên 2 flag này ghi
`false_positive`.

**c3 f178: tay che mắt trái.** Cả 8 điểm `mattrai` để `occluded` với lý do `hand`, vẫn chấm vị trí ước lượng vì nhìn
hình vẫn đoán được mắt nằm đâu. Như vậy đúng định nghĩa occluded ở mục 4.3, flag `VISIBILITY_MIN` là `false_positive`.

**c2: `face_uid` để trống.** Lỗi này `check` không báo. Nhóm thấy khi mở `faces.csv` (normalize tự điền giá trị tạm
kiểu `<ảnh>#g<n>`). Ghi `confirmed` trong review log, cần người gán c2 điền `g03-c2-drv` / `g03-c2r-drv` rồi export lại.

**Các đoạn sát ngưỡng.** c1 nhắm mắt 71..85 và c3 nhắm mắt 125..139 đều 15 frame nên event là `false`. c1 há miệng
126..154 được 29 frame nên `yawn_event=false`. Ngược lại c1 nhắm 18..33 (16 frame) và c3 ngáp 55..84 (30 frame) là
`true`. Nhóm đã xem lại frame đầu và cuối các đoạn này trên video.

**Che khuất ở c3.** Tay che mắt 174..192 thì `eye=occluded` và `eyes_closed_event=unknown`. Kính râm 228..254 thì hai
mắt occluded, `gaze=unknown`. Khẩu trang 296..329 và 360..394 thì `mouth=occluded`, `yawn_event=unknown`. Không nối
event qua các đoạn unknown này.

**Chưa thống nhất.** c1 để `gaze` và `phone_event` là unknown cả clip, trong khi c2, c3 gán `road` cho tư thế nhìn
thẳng giống vậy. c2 để `head=front` cả lúc nhìn gương hoặc nhìn sang bên, nhưng trên hình đầu chỉ xoay rất nhẹ. Hai
điểm này ghi `unresolved` và không tính vào tỉ lệ lỗi.

**Ảnh thật LaPa.** c1r mặt nghiêng (2 điểm occluded), c2r bị kính râm che (26 điểm outside), c3r biểu cảm mạnh (50
điểm visible).

## 3. Đồng thuận giữa hai người gán c1

Chạy `compare --ref work/after --pred work/overlap --intersect`, kết quả ở `qc/agreement.json`. Bản tham chiếu là của
người gán c1, không phải gold, nên số này là độ đồng thuận chứ không phải độ chính xác.

| Phần | Kết quả |
|---|---|
| State (480 frame) | agreement 1,0 ở `eye_left`, `eye_right`, `eye`, `mouth`, `head`, `yawn_event`, `eyes_closed_event` |
| `gaze`, `phone_event` | không so được (n = 0) vì cả hai người đều để unknown |
| Event | eyes_closed 18..33 trùng khớp (tIoU 1,0); đoạn 466..479 cả hai đều pending |
| Landmark (3 ảnh, 150 điểm) | 113 điểm so được đều trong dung sai, NME 0,005; 37 điểm ở f28 bị tính thiếu |

Phân xử (`qc/disagreements.csv`): ở ảnh f28, bản `-r2` quên Group 5 skeleton với box face nên 37 điểm không ghép được
vào mặt. Vị trí các điểm này lệch chưa tới 2 px so với bản gốc. Nhóm giữ bản gốc.

Lúc đầu bản `day21-g03-state-g03-c1-r2.zip` mới nhất bị lỗi `BAD_FRAME_MAP` vì được export từ trang job, file không
có tên task. Nhóm thêm dòng `g03,g03-c1,state,15,15,,2,...` vào `assignments.csv` (có trong
`submission/manifest/`). Căn cứ là bản export trước đó của cùng người gán, export theo task, ghi task 15, job 15, tên
`day21-g03-state-g03-c1-r2`.

## 4. Hạn chế

- Overlap chỉ có c1. State khớp 100 % nhưng `gaze` và `phone_event` không so được, nên chưa biết hai người có hiểu
  guideline gaze giống nhau không. Clip c1 bản `-r2` được nhận ra nhờ `assignments.csv` chứ không phải nhờ tên task.
- `face_uid` c2 chưa sửa và `check` không bắt lỗi này, nên "0 error" sau khi sửa chưa phản ánh hết lỗi còn lại.
- Khi review trực quan, nhóm chỉ xem các frame chuyển trạng thái và ảnh chồng landmark của 9 ảnh tổng hợp, chưa xem
  hết từng frame. Nhóm có dùng coding agent để dựng ảnh chồng và gom số liệu; các dòng nào chưa có người kiểm lại thì
  cột `reviewer` vẫn ghi rõ.
- Mục A7 của 3 ảnh LaPa trong phiếu QC còn trống.
- File ZIP c1 sau sửa giống hệt lần 1 vì c1 không có flag error, điều đó không có nghĩa là c1 đã được soát hết.
- Một số ZIP c2 và overlap từng được commit kèm tên tài khoản CVAT và email. Bản nộp đã làm sạch nhưng lịch sử Git của
  repo vẫn còn bản cũ.
