# C-Quiz — Hệ thống thi trắc nghiệm trực tuyến

Hệ thống thi trắc nghiệm thời gian thực theo kiến trúc **client–server TCP**: server C hiệu năng cao, giao thức tự định nghĩa trên TCP, đồng bộ đa client, kèm **web client React** hiện đại và **desktop client PyQt5**.

## Tính năng

### Thí sinh
- Đăng ký / đăng nhập, phiên làm việc bằng token (tự khôi phục sau khi refresh/mất kết nối)
- Tham gia phòng thi theo thời gian thực: sảnh chờ đồng bộ, nhận đề khi chủ phòng bắt đầu
- Làm bài với đồng hồ đếm ngược, nộp bài sớm hoặc tự động nộp khi hết giờ
- Luyện tập cá nhân với đề ngẫu nhiên theo độ khó / chủ đề
- Xem lịch sử thi, chi tiết từng câu trả lời, thống kê tiến bộ

### Chủ phòng / Giám thị
- Tạo phòng thi: số câu, thời lượng, độ khó trộn hoặc phân bổ tùy chọn, theo chủ đề
- Bắt đầu / kết thúc sớm / hủy phòng; chủ phòng có thể **chỉ giám thị** mà không cần làm bài
- Màn hình giám thị thời gian thực: ai đã vào phòng, trạng thái làm bài / đã nộp, đồng hồ phòng
- Bảng xếp hạng và chi tiết bài làm của từng thí sinh ngay khi phòng kết thúc

### Quản trị viên (admin)
- Bảng điều khiển tổng quan toàn hệ thống: ngân hàng câu hỏi, phòng đang hoạt động, bài đã nộp
- Quản lý ngân hàng câu hỏi: thêm / sửa / xóa / import CSV, lọc theo độ khó & chủ đề
- Xem kết quả thi toàn hệ thống, chi tiết từng bài làm
- **Tạo và giám sát phòng thi cho thí sinh** — nhưng không bao giờ được tham gia thi (server từ chối `JOIN`, `PRACTICE`, `ANSWER`, `SUBMIT`... cho tài khoản admin)

## Kiến trúc

```
┌─────────────┐   TCP (length-prefixed frames, pipe-delimited)   ┌──────────────┐
│  PyQt5 GUI  │ ◀──────────────────────────────────────────────▶ │              │
└─────────────┘                                                  │   C server   │
┌─────────────┐        WebSocket        ┌───────────────┐        │  (epoll +    │
│ React web   │ ◀─────────────────────▶ │  WS→TCP gateway│ ◀────▶ │   SQLite)    │
│  client     │                         │  (Node.js)     │        │              │
└─────────────┘                         └───────────────┘        └──────┬───────┘
                                                                        │
                                                                 /data/exam.db
```

- **Framing**: 4 byte length (big-endian) + payload text `TRUONG1|TRUONG2|...` — chống dính/xé gói
- **Đặc tả protocol đầy đủ**: [`docs/protocol.md`](docs/protocol.md)
- **Single-session**: một tài khoản một kết nối; kết nối mới với token hợp lệ được re-attach vào phiên cũ

## Công nghệ

| Thành phần | Công nghệ |
| :---- | :---- |
| Server | C11, TCP socket, SQLite3, SHA-256, Makefile |
| Web client | React 18, Vite, TailwindCSS, Zustand, lucide-react |
| Web gateway | Node.js, `ws` (WebSocket ↔ TCP bridge) |
| Desktop client | Python 3, PyQt5 |
| Test | Python `unittest` (integration, socket-level), Selenium (UI end-to-end) |
| Triển khai | Docker + docker-compose |

## Chạy nhanh với Docker

```bash
cp env.example .env        # chỉnh ADMIN_PASSWORD và các tham số nếu cần
docker compose up -d --build server web
```

- **Web UI**: http://localhost:8080
- **TCP server**: `localhost:5001` (ánh xạ container `:5000`)
- Tài khoản admin mặc định: `admin` / (giá trị `ADMIN_PASSWORD` trong `.env`, dev mặc định `admin123`)
- Dữ liệu SQLite nằm trong volume `c_quiz_db`; lần đầu khởi động có thể seed ngân hàng câu hỏi mẫu (`SEED_MOCK`)

Desktop client PyQt5 (chạy trên host):

```bash
pip install -r requirements.txt
python gui/main.py            # chỉnh SERVER_HOST/PORT nếu cần
```

## Testing

```bash
# Integration — 130 test socket-level chạy trong container apitest
docker compose up -d --build apitest
docker exec -w /app c-quiz-apitest python3 -B -m unittest discover -s tests/integration

# UI end-to-end (Selenium, cần server + web đang chạy)
python tools/test_web_ui.py            # 56 kịch bản luồng thí sinh/chủ phòng
python tools/verify_admin_proctor.py   # admin tạo phòng & giám thị trọn vẹn
python tools/verify_admin_dashboard.py # phân quyền admin trên UI
```

## Cấu trúc thư mục

```
src/            # server C: protocol, auth, session, room, exam, practice, question, db layers
web/            # web client React + gateway WS↔TCP, Dockerfile riêng
gui/            # desktop client PyQt5 (main.py + screens/)
tests/          # integration test python (socket-level, unittest)
tools/          # selenium verification, load test, import ngân hàng câu hỏi, tiện ích dev
docs/           # protocol.md + tài liệu kỹ thuật + screenshots
data/           # CSV ngân hàng câu hỏi mẫu + script seed
docker/         # entrypoint scripts
```

## Ảnh chụp màn hình

| Đăng nhập | Tổng quan | Sảnh phòng |
| :--: | :--: | :--: |
| ![login](docs/screenshots/01-login.png) | ![dashboard](docs/screenshots/02-dashboard.png) | ![lobby](docs/screenshots/03-lobby.png) |

| Phòng chờ | Làm bài | Giám thị |
| :--: | :--: | :--: |
| ![waiting](docs/screenshots/04-waiting.png) | ![exam](docs/screenshots/05-exam.png) | ![monitor](docs/screenshots/09-monitor.png) |

## Giấy phép

Đồ án môn Lập trình mạng — mã nguồn phục vụ mục đích học tập.
