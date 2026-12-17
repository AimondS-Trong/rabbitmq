# Bài thực hành: Publisher–Subscriber với RabbitMQ

- **Publisher:** `dang_ky_service.py` gửi sự kiện đăng ký môn (`message_id`, `student_id`, `course_id`, `credits`) ở chế độ bền vững (`delivery_mode=Persistent`) lên `fanout` exchange `dang_ky_mon` (`durable=True`).
- **4 Subscribers:** `email_service.py` (`q_email`), `hoc_phi_service.py` (`q_hoc_phi`), `tkb_service.py` (`q_tkb`), và chương trình mở rộng `thong_ke_service.py` (`q_thong_ke`).

---

## Câu 1: Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

**Có.** Cả 3 chương trình Email, Học phí và Thời khóa biểu đều nhận được cùng thông báo `MSG-001` (`SV001`, môn `KTPM01`, `3` tín chỉ) vì `dang_ky_service.py` gửi sự kiện lên `fanout` exchange `dang_ky_mon`, và mỗi subscriber dùng một hàng đợi riêng (`q_email`, `q_hoc_phi`, `q_tkb`) đã bind vào exchange đó nên RabbitMQ nhân bản thông báo tới cả 3 nơi: Email in xác nhận, Học phí cộng `1,500,000 VND`, Thời khóa biểu thêm `['KTPM01']`.

![Minh chứng Câu 1: Email, Học phí và Thời khóa biểu đều nhận MSG-001](png/a1.png)

---

## Câu 2: Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

Khi cả 3 cùng đọc chung một hàng đợi `q_chung` (`--shared-queue`), mỗi thông báo chỉ được **duy nhất 1 chương trình** nhận theo kiểu chia vòng tròn (Competing Consumers / Round-Robin), 2 chương trình còn lại không nhận được. Trong minh chứng khi gửi 3 thông báo `MSG-001`, `MSG-002`, `MSG-003`: Email chỉ nhận `MSG-001`, Học phí chỉ nhận `MSG-002`, Thời khóa biểu chỉ nhận `MSG-003`.

**Vì sao:** Một queue trong RabbitMQ chỉ giao mỗi message cho một consumer duy nhất để xử lý và `ack`; muốn tất cả subscriber cùng nhận đủ thì mỗi bên phải có queue riêng bind vào `fanout` exchange.

![Minh chứng Câu 2: Cả 3 subscriber cùng đọc queue q_chung](png/2a.png)

---

## Câu 3: Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

- **Trường hợp bị mất (`--temp-queue`):** Nếu dùng hàng đợi tạm (`exclusive=True`, `auto_delete=True`), khi tắt Học phí thì queue tạm (`amq.gen-...`) bị xóa ngay khỏi RabbitMQ. Khi đăng ký 5 môn mẫu (`MSG-001` đến `MSG-005`), Email và TKB nhận đủ 5 môn, còn Học phí bật lại tạo queue tạm mới nên **mất cả 5 thông báo**.

![Minh chứng Câu 3a: Mất cả 5 thông báo khi dùng hàng đợi tạm](png/3a.png)

- **Cách sửa & kết quả nhận đủ 5/5:** Khai báo hàng đợi cố định và bền vững (`q_hoc_phi`, `durable=True`, chạy trước để bind vào `dang_ky_mon`), gửi message ở chế độ bền vững (`delivery_mode=Persistent`) và xác nhận thủ công (`manual ack`). Khi tắt Học phí và đăng ký 5 môn (`KTPM01`, `CSDL02`, `MMT03`, `AI04`, `WEB05` — tổng 15 tín chỉ), RabbitMQ giữ lại cả 5 message trong `q_hoc_phi`; khi bật lại, Học phí nhận **đủ cả 5/5 thông báo** và cộng đúng tổng tiền `7,500,000 VND`.

![Minh chứng Câu 3b: Nhận đủ 5 thông báo sau khi sửa với queue durable](png/3b.png)

---

## Câu 4: Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

**Không cần sửa chương trình Đăng ký.** Publisher (`dang_ky_service.py`) chỉ gửi sự kiện vào exchange `dang_ky_mon` và không phụ thuộc vào danh sách subscriber. Chỉ cần viết thêm `thong_ke_service.py` tạo queue riêng `q_thong_ke` rồi bind vào `dang_ky_mon`. Trong minh chứng, sau khi gửi đăng ký môn `KTPM01` cho `SV001` (`MSG-001`) và `SV002` (`MSG-002`), cả 3 service cũ vẫn chạy bình thường đồng thời `thong_ke_service.py` tự động nhận đủ và cập nhật sĩ số `KTPM01: 1 SV` → `KTPM01: 2 SV`.

![Minh chứng Câu 4: Thêm chương trình Thống kê sĩ số không cần sửa Đăng ký](png/4a.png)

---

## Câu 5: Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

- **Có bị cộng 2 lần nếu chưa chống trùng (`--no-dedup`):** Khi gửi `MSG-001` (`SV001`, `KTPM01`, 3 TC) rồi gửi lại đúng `MSG-001`, Học phí cộng tiền 2 lần liên tiếp từ `1,500,000 VND` lên `3,000,000 VND`.

![Minh chứng Câu 5a: Bị cộng học phí 2 lần khi chưa xử lý chống trùng](png/5a.png)

- **Cách sửa (Idempotent Consumer):** Mỗi thông báo gắn một mã duy nhất (`message_id`), chương trình Học phí lưu danh sách `message_id` đã xử lý (trong `data/hoc_phi_state.json`). Khi nhận lại `MSG-001` đã tồn tại, hệ thống in `[BỎ QUA - TRÙNG]`, **giữ nguyên tổng `1,500,000 VND`** và vẫn gửi `ack` để xóa message khỏi hàng đợi.

![Minh chứng Câu 5b: Bỏ qua thông báo trùng bằng message_id](png/5b.png)

---

## Cách chạy nhanh

```powershell
docker run -d --name rabbit -p 5672:5672 -p 15672:15672 rabbitmq:4-management
cd D:\pubsub-rabbitmq
.\.venv\Scripts\python.exe email_service.py
.\.venv\Scripts\python.exe hoc_phi_service.py
.\.venv\Scripts\python.exe tkb_service.py
.\.venv\Scripts\python.exe dang_ky_service.py
```

Xem kịch bản chi tiết từng lệnh trong [HUONG_DAN_MINH_CHUNG.md](HUONG_DAN_MINH_CHUNG.md).
