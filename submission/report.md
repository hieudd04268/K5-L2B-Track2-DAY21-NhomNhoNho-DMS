# Báo cáo Day 21 · DMS — nhóm g03

CVAT 2.82.0, dms_lab 1.1.0, guideline dms-lab-v1.1. Ba clip tổng hợp 16 s (480 frame, 30 fps) và 12 ảnh landmark
(9 ảnh tổng hợp + 3 ảnh thật LaPa).

## 1. Số liệu trước và sau

| | Lần 1 (`qc/before`) | Sau sửa (`qc/after`) |
|---|---:|---:|
| Flag tổng | 12 | 3 |
| blocker / error / review | 0 / 10 / 2 | 0 / 0 / 3 |
| `BAD_GROUP` | 8 | 0 |
| `MISSING_DRIVER` | 1 | 0 |
| `EVENT_STATE_CONFLICT` | 1 | 0 |
| `EVENT_DURATION` (review) | 2 | 2 |
| `VISIBILITY_MIN` (review) | 0 | 1 |

`VISIBILITY_MIN` chỉ xuất hiện sau khi sửa vì ở lần 1 skeleton c3 chưa nằm trong group của box face, nên luật đếm
điểm visible theo mặt chưa chạy tới.

Tỉ lệ lỗi đã xác nhận theo tầng (`qc/qc_summary.json`; mẫu số không cộng chéo tầng):

| Tầng | Mẫu số | Lần 1 | Sau sửa |
|---|---:|---:|---:|
| A_state_frames (frame) | 1440 | 480 (33,3 %) | 0 (0 %) |
| A_landmark_points (điểm) | 600 | 400 (66,7 %), hệ thống | 0 (0 %) |
| A_landmark_faces (box face) | 12 | 8 (66,7 %), hệ thống | 4 (33,3 %) |
| B_events (event) | 6 / 5 | 1 (16,7 %) | 0 (0 %) |

Cách đếm: frame state lỗi là frame có ít nhất một lỗi đã xác nhận (c2 thiếu `driver_id` trên cả 480 frame, trong đó
`phone_event` sai ở 180..479). Điểm landmark lỗi là điểm thuộc skeleton không cùng group với box face (8 mặt × 50).
Box face lỗi là box có `group_id=0` hoặc `face_uid` rỗng.

**Quyết định:** lần 1 là **Rework (batch)** vì lỗi group có tính hệ thống (c2 và c3). Sau sửa vẫn là
**Rework (batch)** vì tầng box face còn 4/12 = 33 % (lỗi `face_uid` c2 chưa sửa); ba tầng còn lại đã về 0 %. Sửa xong
`face_uid` c2 thì mọi tầng ≤ 5 % và quyết định sẽ là Release.

## 2. Ca khó và cách phân xử

* **c2 — sự kiện điện thoại kéo dài sai.** Lần 1 `phone_event=true` từ 180 tới hết clip trong khi `gaze` không phải
  `phone`. Theo guideline 4.2, event phải có bằng chứng `gaze=phone` liên tục. Sau sửa chỉ còn event 99..128 (30 frame,
  đúng ngưỡng 1 s) khớp đoạn `gaze=phone`.
* **c1, c3 — nhắm mắt chạm biên cuối clip.** `eyes_closed` 466..479 (14 frame) và 472..479 (8 frame) ngắn hơn ngưỡng
  16 frame nhưng bị cắt bởi biên clip. Giữ `true` + `partial_event`; công cụ ghi `pending`, không tính positive. Ghi là
  `false_positive` trong review log.
* **c3 f178 — tay che mắt trái.** Cả 8 điểm `mattrai` để `occluded` + `visibility_reason=hand`, vẫn đặt vị trí ước
  lượng vì hình dạng mắt còn suy ra được. Đúng định nghĩa occluded ở guideline 4.3, nên flag `VISIBILITY_MIN` là
  `false_positive`.
* **c2 — `face_uid` rỗng.** `check` không có luật cho trường này; nhóm phát hiện khi đọc `faces.csv` (normalize sinh
  giá trị tạm `<ảnh>#g<n>`). Ghi `confirmed` trong review log, cần annotator c2 điền `g03-c2-drv` / `g03-c2r-drv` và
  export lại.
* **Bẫy ngưỡng event (xem trực quan).** c1 nhắm mắt 71..85 (15 frame) và c3 125..139 (15 frame) để
  `eyes_closed_event=false`; c1 há miệng 126..154 (29 frame) để `yawn_event=false`; c1 18..33 (16 frame) và c3 yawn
  55..84 (30 frame) là `true`. Biên đều khớp frame trên video.
* **Che khuất ở c3.** Tay che mắt trái 174..192 → `eye=occluded`, `eyes_closed_event=unknown`; kính râm 228..254 → hai
  mắt occluded, `gaze=unknown`; khẩu trang 296..329 và 360..394 → `mouth=occluded`, `yawn_event=unknown`. Không nối event
  qua đoạn unknown.
* **Chưa phân xử xong.** c1 để `gaze=unknown` và `phone_event=unknown` suốt clip, trong khi c2/c3 gán `road` cho cùng tư
  thế nhìn thẳng (`MANUAL-GAZE-g03-c1`). c2 để `head=front` khi nhìn gương/sang bên, nhưng ảnh chỉ xoay nhẹ
  (`MANUAL-HEAD-g03-c2`). Cả hai ghi `unresolved`, không tính vào tỉ lệ lỗi đã xác nhận.
* **Ảnh thật LaPa.** c1r mặt nghiêng (2 điểm occluded), c2r bị che (26 điểm outside), c3r biểu cảm mạnh (50 visible).

## 3. Đồng thuận giữa hai người gán c1

`compare --ref work/after --pred work/overlap --intersect` (`qc/agreement.json`). Tham chiếu là annotator A, không phải
gold, nên đây là **độ đồng thuận**, không phải độ chính xác.

| Tầng | Kết quả |
|---|---|
| State (480 frame) | agreement 1,0 ở `eye_left`, `eye_right`, `eye`, `mouth`, `head`, `yawn_event`, `eyes_closed_event` (κ = 1,0 nơi tính được) |
| `gaze`, `phone_event` | n = 0: cả hai người để unknown cả clip nên bị loại khỏi mẫu số |
| Event | eyes_closed 18..33 khớp tuyệt đối (tIoU 1,0); đoạn 466..479 cả hai đều pending |
| Landmark (3 ảnh, 150 điểm) | 113 điểm so được đều trong dung sai, NME 0,005; 37 điểm ở f28 tính "missing" |

Phân xử (`qc/disagreements.csv`): ở f28 bản `-r2` quên Group 5 skeleton với box face nên 37 điểm không ghép được mặt;
vị trí các điểm đó lệch < 2 px so với bản A. Giữ bản A. `gaze` unknown ở cả hai bản không phải bất đồng nhưng là điểm
yếu chung (xem `MANUAL-GAZE-g03-c1`).

Bản `day21-g03-state-g03-c1-r2.zip` mới nhất được export từ **job** (`<meta><job>`, không có tên task), nên lúc đầu
`normalize` dừng với `BAD_FRAME_MAP`. Nhóm thêm dòng `g03,g03-c1,state,15,15,,2,...` vào `assignments.csv`
(`submission/manifest/assignments.csv`). Căn cứ: bản export theo task trước đó của cùng người gán ghi task 15, job 15,
tên `day21-g03-state-g03-c1-r2`, cùng thời điểm tạo.

## 4. Hạn chế

* Overlap chỉ có c1. Đồng thuận state 100 % nhưng `gaze`/`phone_event` không được so (cả hai unknown), nên không
  chứng minh được hai người hiểu guideline gaze giống nhau. Ánh xạ job 15 dựa vào `assignments.csv` chứ không dựa vào
  tên task trong ZIP.
* Lỗi `face_uid` c2 chưa sửa; `check` không bắt lỗi này, nên số flag sau sửa (0 error) đánh giá thấp lỗi còn lại.
* Review trực quan (A2, A3, A7, B3 trong phiếu QC) xem các frame chuyển trạng thái và overlay landmark trên 9 ảnh tổng
  hợp, có AI hỗ trợ; cột `reviewer` ghi rõ cần người duyệt. Chưa xem từng frame giữa hai lần chuyển trạng thái.
* A7 của 3 ảnh thật LaPa và B5 (overlap c1) còn trống: ảnh thật không đưa ra công cụ ngoài, overlap chưa có số liệu.
* Số lỗi ở tầng state lần 1 bị chi phối bởi một lỗi thuộc tính track (`driver_id`) lặp trên mọi frame; nó không phản
  ánh chất lượng gán state từng frame.
* ZIP c1 sau sửa giống hệt lần 1 vì c1 không có flag error; không có nghĩa c1 đã được review trực quan đầy đủ.
* Các ZIP c2 và overlap từng được commit kèm tên tài khoản CVAT và email. Bản trong bài nộp đã làm sạch, nhưng lịch sử
  Git của repo public vẫn còn bản cũ.
