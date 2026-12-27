# C-Quiz Web UI v2

Giao diện web chuyên nghiệp cho hệ thống thi trắc nghiệm, chạy **song song** với
ứng dụng PyQt5 (`gui/`) — không thay đổi server C hay client desktop.

```
web/
├── Dockerfile            # multi-stage: build React client + chạy gateway
├── gateway/
│   ├── package.json
│   ├── server.mjs        # WebSocket <-> TCP bridge + static host (SPA)
│   ├── mock-server.mjs   # mock TCP server để test bridge (dev tool)
│   └── test-client.mjs   # WS client test (dev tool)
└── client/
    ├── package.json
    ├── vite.config.js    # dev proxy /ws -> gateway:8080
    └── src/
        ├── proto.js      # escape/unescape/build_cmd/parse (port của gui/proto.py)
        ├── net.js        # NetClient: WS transport (port của gui/net.py)
        ├── store.js      # Zustand AppState (port của gui/state.py)
        ├── hooks.js      # useNetHandlers + usePending (routing response/event)
        ├── components/   # ui.jsx, Layout (sidebar), QuestionPalette, Countdown
        ├── demo/         # ngân hàng câu hỏi mẫu cho chế độ offline
        └── pages/        # Login, Dashboard, Lobby, Waiting, Exam, Result, History, Admin, Demo
```

## Kiến trúc

```
Trình duyệt (React SPA)
   │  WS text: "LOGIN|user|pass"  /  nhận "OK|...", "ERR|...", "EVT|..."
   ▼
gateway/server.mjs  ──WS /ws?host=&port=──►  TCP frame [4B BE len][payload]
   │  (Node.js, port 8080)                        │
   │  static host client/dist                     ▼
   └──────────────────────────────►  server C (src/server.c, port 5000)
```

- Mỗi tab trình duyệt = 1 kết nối WS = 1 phiên TCP riêng trên server C
  (giống hệt PyQt5 `NetThread`).
- Gateway chỉ làm 2 việc: bọc payload thành frame 4-byte và phục vụ file tĩnh.
  Toàn bộ logic protocol nằm ở client (`src/proto.js`).

## Chạy nhanh (development)

```bash
# 1. Cần server C đang chạy (mặc định 127.0.0.1:5000)

# 2. Gateway (terminal 1)
cd web/gateway
npm install
PORT=8080 QUIZ_SERVER_HOST=127.0.0.1 QUIZ_SERVER_PORT=5000 node server.mjs

# 3. Client dev server (terminal 2) — Vite proxy /ws -> gateway:8080
cd web/client
npm install
npm run dev        # mở http://localhost:5173
```

## Chạy production (build + gateway)

```bash
cd web/client && npm install && npm run build   # ra web/client/dist
cd ../gateway && npm install
PORT=8080 QUIZ_SERVER_HOST=127.0.0.1 QUIZ_SERVER_PORT=5000 node server.mjs
# mở http://localhost:8080
```

## Docker

```bash
docker compose up -d --build server web
# Web UI:  http://localhost:8080  (đổi host port: WEB_PORT=8081 docker compose up -d web)
# PyQt5:   http://localhost:6080 (noVNC) — vẫn giữ nguyên
# Tắt web riêng: docker compose stop web
```

## Chế độ demo offline

Trang `/demo` (hoặc nút "Dùng thử offline" ở màn đăng nhập) cho phép làm bài
trắc nghiệm hoàn toàn trên trình duyệt với ngân hàng câu hỏi mẫu — không cần
server C. Hữu ích để demo giao diện khi server chưa sẵn sàng.

## Biến môi trường gateway

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `PORT` | `8080` | Port HTTP/WS của gateway |
| `STATIC_DIR` | `../client/dist` | Thư mục client đã build |
| `QUIZ_SERVER_HOST` | `127.0.0.1` | Backend C server mặc định |
| `QUIZ_SERVER_PORT` | `5000` | Backend C server mặc định |
| `MAX_FRAME` | `262144` | Kích thước frame tối đa (khớp `MAX_SEND_PAYLOAD`) |

Client có thể override host/port backend qua query `/ws?host=X&port=Y`
(màn Login cho nhập Server/Port giống PyQt5).
