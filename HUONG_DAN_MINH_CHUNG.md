# Hướng dẫn thực hành & lấy minh chứng ảnh cho 5 câu hỏi (Slide 10)

> **Mục tiêu nộp bài (Slide 10):** Mỗi câu có **1 đoạn trả lời ngắn** kèm **ảnh chụp màn hình làm bằng chứng** từ chính chương trình của mình (và RabbitMQ Web UI).

---

## A. Chuẩn bị trước khi chụp ảnh

### 1. Khởi động RabbitMQ & mở Web UI
1. Mở ứng dụng **Docker Desktop** trên Windows và chờ biểu tượng Docker báo *Running*.
2. Mở PowerShell, chạy lệnh khởi tạo RabbitMQ (theo Slide 8):
   ```powershell
   docker run -d --name rabbit -p 5672:5672 -p 15672:15672 rabbitmq:4-management
   ```
   *(Nếu đã từng tạo container `rabbit`, chạy `docker start rabbit`)*
3. Mở trình duyệt vào `http://localhost:15672` và đăng nhập:
   - Username: `guest`
   - Password: `guest`

### 2. Mẹo sắp xếp màn hình để chụp ảnh đẹp, rõ minh chứng
- Dùng **Windows Terminal** chia 4 ô (nhấn `Alt + Shift + D` để chia đôi theo chiều dọc, `Alt + Shift + -` để chia ngang):
  - **Ô 1 (góc trên trái):** `dang_ky_service.py` (Publisher)
  - **Ô 2 (góc trên phải):** `email_service.py` (Subscriber 1)
  - **Ô 3 (góc dưới trái):** `hoc_phi_service.py` (Subscriber 2)
  - **Ô 4 (góc dưới phải):** `tkb_service.py` (Subscriber 3)
- Chụp ảnh nhanh trên Windows bằng **`Win + Shift + S`** (Snipping Tool).
- Khi cần khoanh tròn / đánh số thứ tự để giảng viên dễ nhìn, dùng ngay công cụ bút vẽ (Pen/Highlighter) trong Snipping Tool sau khi chụp.
- Trước mỗi câu mới, chạy lệnh dọn sạch dữ liệu & queue cũ để số liệu trong ảnh sạch sẽ:
  ```powershell
  cd D:\pubsub-rabbitmq
  .\.venv\Scripts\python.exe reset_demo.py --rabbitmq
  ```

---

## B. Kịch bản chạy, cách chụp ảnh minh chứng & câu trả lời từng câu

### Câu 1: Đăng ký 1 môn: Email, Học phí, Thời khóa biểu có đều nhận được thông báo không?

#### Cách chạy
1. Dọn sạch dữ liệu:
   ```powershell
   cd D:\pubsub-rabbitmq
   .\.venv\Scripts\python.exe reset_demo.py --rabbitmq
   ```
2. Mở 3 ô terminal cho 3 subscriber:
   - Ô Email: `.\.venv\Scripts\python.exe email_service.py`
   - Ô Học phí: `.\.venv\Scripts\python.exe hoc_phi_service.py`
   - Ô TKB: `.\.venv\Scripts\python.exe tkb_service.py`
3. Mở ô Publisher:
   ```powershell
   .\.venv\Scripts\python.exe dang_ky_service.py
   ```
   Chọn `[1] Đăng ký 1 môn học mới` → nhấn `Enter` 3 lần để gửi mặc định (`SV001`, `KTPM01`, `3` tín chỉ, `MSG-001`).

#### Cách lấy minh chứng ảnh
- **Ảnh 1a (`cau1_terminals.png`):** Chụp **cả 4 ô terminal trong 1 khung hình** (1 ô Đăng ký gửi `MSG-001` và 3 ô Email, Học phí, TKB đều in dòng đã xử lý cùng `message_id=MSG-001`).
  - *Điểm cần khoanh/nhấn mạnh:* Khoanh đỏ `MSG-001` ở cả 4 cửa sổ để chứng minh **cùng 1 thông báo nhưng cả 3 nơi đều nhận được**.
- **Ảnh 1b (`cau1_webui_exchange.png`) *(tùy chọn bổ sung)*:** Vào RabbitMQ Web UI → tab **Exchanges** → bấm vào **`dang_ky_mon`** → mở mục **Bindings**. Chụp màn hình cho thấy exchange kiểu `fanout` đang bind tới 3 queue riêng: `q_email`, `q_hoc_phi`, `q_tkb`.

#### Câu trả lời ngắn mẫu
> **Có.** Cả 3 chương trình Email, Học phí và Thời khóa biểu **đều nhận được** thông báo đăng ký môn. Vì chương trình Đăng ký gửi sự kiện lên `fanout` exchange (`dang_ky_mon`), và mỗi subscriber sử dụng một hàng đợi riêng (`q_email`, `q_hoc_phi`, `q_tkb`) đã bind vào exchange đó nên RabbitMQ nhân bản (copy) thông báo tới cả 3 hàng đợi.

---

### Câu 2: Nếu cả 3 chương trình cùng đọc một hàng đợi thì chuyện gì xảy ra? Vì sao?

#### Cách chạy
1. Tắt các subscriber đang chạy bằng `Ctrl + C` và dọn sạch:
   ```powershell
   .\.venv\Scripts\python.exe reset_demo.py --rabbitmq
   ```
2. Khởi động cả 3 subscriber với cờ `--shared-queue` (cả 3 đều đọc chung queue `q_chung`):
   - Ô Email: `.\.venv\Scripts\python.exe email_service.py --shared-queue`
   - Ô Học phí: `.\.venv\Scripts\python.exe hoc_phi_service.py --shared-queue`
   - Ô TKB: `.\.venv\Scripts\python.exe tkb_service.py --shared-queue`
3. Ở ô Publisher (`dang_ky_service.py`), chọn `[1]` và đăng ký **3 môn liên tiếp** (hoặc chạy nhanh lệnh sau 3 lần / dùng `[3]` gửi 5 môn):
   ```powershell
   .\.venv\Scripts\python.exe dang_ky_service.py --student SV001 --course KTPM01 --credits 3
   .\.venv\Scripts\python.exe dang_ky_service.py --student SV001 --course CSDL02 --credits 3
   .\.venv\Scripts\python.exe dang_ky_service.py --student SV001 --course MMT03 --credits 3
   ```

#### Cách lấy minh chứng ảnh
- **Ảnh 2a (`cau2_shared_queue.png`):** Chụp cả 4 ô terminal trong 1 khung hình:
  - Ô Publisher gửi 3 message (`MSG-001`, `MSG-002`, `MSG-003`).
  - Nhưng ở 3 ô Subscriber: mỗi ô chỉ nhận **1 message khác nhau** (ví dụ Email nhận `MSG-001`, Học phí nhận `MSG-002`, TKB nhận `MSG-003` — không ô nào nhận đủ cả 3!).
  - *Điểm cần khoanh:* Khoanh dòng `Queue: q_chung` trên banner của cả 3 subscriber và khoanh các `message_id` bị chia lẻ ở mỗi ô.
- **Ảnh 2b (`cau2_webui_q_chung.png`) *(tùy chọn bổ sung)*:** Vào RabbitMQ Web UI → **Queues and Streams** → bấm vào `q_chung` → mở mục **Consumers** cho thấy có **3 consumer** cùng bám vào 1 queue duy nhất.

#### Câu trả lời ngắn mẫu
> Mỗi thông báo chỉ được **1 trong 3 chương trình** nhận (chia vòng tròn kiểu Round-Robin/Competing Consumers), các chương trình còn lại bị mất thông báo đó. **Vì sao:** Trong RabbitMQ, một message trong cùng một hàng đợi chỉ được giao và `ack` bởi duy nhất một consumer; khi 3 chương trình cùng đọc một queue (`q_chung`), chúng cạnh tranh lấy message của nhau thay vì nhận bản sao như mô hình Pub/Sub (mỗi subscriber một queue riêng).

---

### Câu 3: Tắt Học phí, đăng ký 5 môn rồi bật lại: Học phí có nhận đủ 5 không? Nếu mất thì sửa thế nào?

> **Lưu ý cực kỳ quan trọng (Slide 8):** Phải chạy `hoc_phi_service.py` **ít nhất 1 lần trước khi tắt** để RabbitMQ tạo và bind queue `q_hoc_phi` vào exchange `dang_ky_mon`. Nếu chưa từng tạo/bind queue lúc gửi, message sẽ bị drop ngay tại exchange.

Bài này nên chụp **2 phần** để minh họa trọn vẹn cả trường hợp *bị mất* và trường hợp *đã sửa (nhận đủ 5)*:

#### Phần 1: Trường hợp bị mất (khi dùng hàng đợi tạm `--temp-queue`)
1. Dọn sạch: `.\.venv\Scripts\python.exe reset_demo.py --rabbitmq`
2. Bật Email & TKB bình thường. Bật Học phí ở chế độ queue tạm (không durable, `auto_delete=True`):
   ```powershell
   .\.venv\Scripts\python.exe hoc_phi_service.py --temp-queue
   ```
3. Nhấn `Ctrl + C` **tắt Học phí** (queue tạm tự xóa khỏi RabbitMQ).
4. Ở Publisher, chọn `[3] Đăng ký nhanh 5 môn mẫu` (hoặc chạy `.\.venv\Scripts\python.exe dang_ky_service.py --batch5`).
5. Bật lại Học phí (`.\.venv\Scripts\python.exe hoc_phi_service.py --temp-queue`):
   - **Kết quả:** Email và TKB nhận đủ 5 môn, còn Học phí **im lặng hoàn toàn (mất cả 5 thông báo)**.
   - **Ảnh 3a (`cau3_mat_message_temp_queue.png`):** Chụp Publisher vừa gửi 5 môn + Học phí vừa bật lại nhưng không nhận được thông báo nào (trong khi Email/TKB đã nhận).

#### Phần 2: Trường hợp đã sửa (nhận đủ 5 môn với queue durable + message persistent + manual ack)
1. Dọn sạch: `.\.venv\Scripts\python.exe reset_demo.py --rabbitmq`
2. Bật Email, TKB và **Học phí mặc định** (`.\.venv\Scripts\python.exe hoc_phi_service.py`) để tạo và bind `q_hoc_phi` (`durable=True`).
3. Nhấn `Ctrl + C` **tắt Học phí**.
4. *(Chụp ảnh lúc đang chờ — tùy chọn)* Vào Web UI → **Queues and Streams** sẽ thấy `q_hoc_phi` có **Ready = 5** sau bước 5.
5. Ở Publisher, chạy `[3] Đăng ký nhanh 5 môn mẫu` (`MSG-001` đến `MSG-005`).
   - Lúc này có thể chụp **Ảnh 3b (`cau3_webui_ready5.png`)**: Web UI cho thấy `q_hoc_phi` đang giữ **5 message (Ready: 5)** dù chương trình Học phí đang tắt!
6. Bật lại Học phí:
   ```powershell
   .\.venv\Scripts\python.exe hoc_phi_service.py
   ```
   - **Kết quả:** Ngay khi khởi động, Học phí nhận và cộng **đủ cả 5 môn** (`KTPM01`, `CSDL02`, `MMT03`, `AI04`, `WEB05`, tổng 15 tín chỉ = `7,500,000 VND`).
   - **Ảnh 3c (`cau3_nhan_du_5.png`):** Chụp terminal Học phí vừa bật lại đã in đủ 5 dòng cộng tiền từ `MSG-001` đến `MSG-005`, tổng tiền `7,500,000 VND`.

#### Câu trả lời ngắn mẫu
> - **Nếu dùng hàng đợi tạm (non-durable, `auto_delete=True`, hoặc queue chưa được bind trước khi gửi):** Khi tắt Học phí, hàng đợi bị xóa nên **5 thông báo bị mất** và lúc bật lại không nhận được gì.
> - **Cách sửa:** Khai báo hàng đợi bền vững (`durable=True`, đặt tên cố định `q_hoc_phi` và đã bind vào exchange trước đó), gửi message ở chế độ bền vững (`delivery_mode=Persistent`), và dùng `manual ack` (`auto_ack=False`). Khi đó RabbitMQ lưu giữ 5 message trong `q_hoc_phi` lúc Học phí tắt và giao lại **đủ cả 5** ngay khi Học phí bật lại.

---

### Câu 4: Muốn thêm chương trình Thống kê sĩ số từng môn, có phải sửa chương trình Đăng ký không?

#### Cách chạy
1. Giữ nguyên `dang_ky_service.py` (KHÔNG sửa dòng code nào của Publisher), cùng các subscriber Email, Học phí, TKB đang chạy.
2. Mở thêm 1 ô terminal mới cho **Subscriber mới** `thong_ke_service.py`:
   ```powershell
   cd D:\pubsub-rabbitmq
   .\.venv\Scripts\python.exe thong_ke_service.py
   ```
3. Ở ô Publisher (`dang_ky_service.py`), đăng ký 2 sinh viên cho thấy sĩ số tăng lên:
   ```powershell
   .\.venv\Scripts\python.exe dang_ky_service.py --student SV001 --course KTPM01 --credits 3
   .\.venv\Scripts\python.exe dang_ky_service.py --student SV002 --course KTPM01 --credits 3
   ```

#### Cách lấy minh chứng ảnh
- **Ảnh 4a (`cau4_them_thong_ke.png`):** Chụp màn hình gồm:
  - Ô Publisher (`dang_ky_service.py`) gửi cho `SV001` và `SV002`.
  - Các subscriber cũ (Email, Học phí, TKB) vẫn chạy bình thường.
  - Ô **Thống kê sĩ số (`thong_ke_service.py`)** mới mở nhận được thông báo và in `Sĩ số hiện tại: KTPM01: 2 SV`.
- **Ảnh 4b (`cau4_webui_4_bindings.png`) *(tùy chọn bổ sung)*:** Web UI → Exchanges → `dang_ky_mon` → Bindings cho thấy có thêm binding thứ 4 tới `q_thong_ke` trong khi code `dang_ky_service.py` giữ nguyên.

#### Câu trả lời ngắn mẫu
> **Không cần sửa chương trình Đăng ký.** Vì theo mẫu Publisher–Subscriber, Publisher chỉ biết gửi sự kiện lên exchange `dang_ky_mon` mà không cần biết có những ai đang nhận. Khi thêm chương trình `thong_ke_service.py`, ta chỉ cần tạo queue riêng (`q_thong_ke`) và bind vào exchange `dang_ky_mon` là tự động nhận được toàn bộ sự kiện đăng ký môn.

---

### Câu 5: Một thông báo bị gửi 2 lần: học phí có bị cộng 2 lần không? Sửa thế nào?

Bài này nên chụp **2 ảnh** (lúc bị lỗi cộng 2 lần & lúc đã sửa chống trùng):

#### Phần 1: Khi chưa xử lý chống trùng (`--no-dedup`)
1. Dọn sạch: `.\.venv\Scripts\python.exe reset_demo.py --rabbitmq`
2. Chạy Học phí ở chế độ tắt chống trùng:
   ```powershell
   .\.venv\Scripts\python.exe hoc_phi_service.py --no-dedup
   ```
3. Ở ô Publisher (`dang_ky_service.py`):
   - Chọn `[1]` gửi 1 môn (`SV001`, `KTPM01`, `3` tín chỉ -> `MSG-001`, tiền 1,500,000 VND).
   - Chọn `[2] Gửi lại thông báo cũ (giữ nguyên message_id)` → chọn `MSG-001`.
4. **Ảnh 5a (`cau5_bi_cong_2_lan.png`):** Chụp terminal Publisher (hiện `[ĐĂNG KÝ - ĐÃ GỬI] MSG-001` và `[ĐĂNG KÝ - GỬI LẠI] MSG-001`) cùng terminal Học phí hiện **bị cộng 2 lần** lên `3,000,000 VND` dù cùng 1 `message_id=MSG-001`.

#### Phần 2: Cách sửa — bật Idempotent Consumer (mặc định của `hoc_phi_service.py`)
1. Tắt Học phí (`Ctrl + C`), dọn sạch (`.\.venv\Scripts\python.exe reset_demo.py --rabbitmq`), rồi chạy Học phí ở chế độ mặc định (đã bật chống trùng theo `message_id`):
   ```powershell
   .\.venv\Scripts\python.exe hoc_phi_service.py
   ```
2. Ở ô Publisher (`dang_ky_service.py`):
   - Chọn `[1]` gửi 1 môn (`SV001`, `KTPM01`, `3` tín chỉ -> `MSG-001`).
   - Chọn `[2]` gửi lại chính `MSG-001` đó.
3. **Ảnh 5b (`cau5_da_sua_chong_trung.png`):** Chụp terminal Publisher (gửi 2 lần `MSG-001`) và terminal Học phí:
   - Lần 1 cộng `+1,500,000 VND` -> Tổng `1,500,000 VND`.
   - Lần 2 in `[HỌC PHÍ] [BỎ QUA - TRÙNG] Đã xử lý message_id=MSG-001 trước đó -> Giữ nguyên tổng: 1,500,000 VND`.

#### Câu trả lời ngắn mẫu
> **Có**, nếu subscriber chỉ cộng tiền trực tiếp mỗi khi nhận message thì khi cùng một thông báo bị gửi 2 lần, học phí sẽ bị **cộng 2 lần** (sai dữ liệu).
> **Cách sửa:** Thiết kế subscriber theo cơ chế **idempotent** (lũy đẳng): gắn cho mỗi thông báo một mã duy nhất (`message_id`), subscriber lưu lại các `message_id` đã xử lý (trong `data/hoc_phi_state.json` hoặc CSDL). Khi nhận lại `message_id` đã có, subscriber bỏ qua không cộng tiền nữa và vẫn `ack` để dọn message khỏi queue.

---

## C. Checklist trước khi nộp bài

- [ ] Câu 1: Có đoạn trả lời + ảnh 4 terminal (nhấn mạnh cùng `message_id` ở cả 3 subscriber).
- [ ] Câu 2: Có đoạn trả lời + ảnh 3 subscriber dùng `q_chung` nhận lẻ mỗi nơi 1 phần.
- [ ] Câu 3: Có đoạn trả lời + ảnh mất message (`--temp-queue`) + ảnh `Ready = 5` / nhận đủ 5 khi dùng `durable` queue.
- [ ] Câu 4: Có đoạn trả lời + ảnh thêm `thong_ke_service.py` chạy cùng mà không sửa `dang_ky_service.py`.
- [ ] Câu 5: Có đoạn trả lời + ảnh bị cộng 2 lần (`--no-dedup`) + ảnh bỏ qua bản trùng nhờ `message_id` (`idempotent`).
