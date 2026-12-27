# Logging — xem và đánh giá luồng hoạt động

| File | Nguồn | Ghi từ |
|---|---|---|
| `logs/server.log` | server C (container `c-quiz-server`) | `LOG_PATH=/app/logs/server.log` trong docker-compose |
| `logs/gui.log` | GUI PyQt5 | `gui/main.py:setup_logging()` (xoay vòng 1MB x 3) |
| `logs/server-legacy.log` | log server trước khi chuyển vào `logs/` | tham khảo lịch sử |

Thư mục `logs/` đã nằm trong `.gitignore` — file log không commit lên git.

Format chung hai phía: `YYYY-MM-DD HH:MM:SS [LEVEL] nội dung` — đối chiếu được theo timestamp.

## Xem nhanh — tools/logs.ps1

```powershell
.\tools\logs.ps1                        # tail 30 dòng cuối cả hai log + follow realtime
.\tools\logs.ps1 -Side server           # chỉ server
.\tools\logs.ps1 -Side gui              # chỉ GUI
.\tools\logs.ps1 -User student01        # luồng của 1 user
.\tools\logs.ps1 -Fd 8                  # luồng của 1 kết nối TCP
.\tools\logs.ps1 -Pattern "WARN|ERROR"  # chỉ cảnh báo/lỗi
.\tools\logs.ps1 -Tail 50 -NoFollow     # in 50 dòng cuối, không follow
```

Tương đương thủ công:

```powershell
docker compose logs -f server                       # terminal của container
Get-Content logs\server.log -Wait -Tail 30
Get-Content logs\gui.log -Wait -Tail 30
Select-String -Path logs\server.log -Pattern "user=admin"
```

## Khóa đối chiếu hai phía

- `fd=N` — một kết nối TCP phía server (mỗi client 1 fd, xuất hiện trong dòng `connected from ...`).
- `user=<name>` — session sau khi login; trace toàn bộ lệnh của 1 người chơi.
- `room=<rid>` / `rid` — mọi sự kiện phòng thi (create/join/start/answer/submit/finish).
- `SEND ...` trong `gui.log` ↔ `cmd=...` trong `server.log` cùng timestamp.
- `EVT ...` trong `gui.log` ↔ event push phía server (`MEMBER_JOINED`, `MEMBER_LEFT`, `EXAM`, `TICK`, `RESULT`, `ROOM_CLOSED`).

## Giới hạn & lưu ý

- `gui.log` tự xoay vòng (`gui.log.1`, `.2`, `.3`); `server.log` append vô hạn — xóa tay khi cần, container ghi tiếp sau restart.
- Mật khẩu được mask ở cả hai phía (`pass=***` server-side, `LOGIN|user|***` client-side).
- `server.log` cũ ở repo root (trước khi đặt `LOG_PATH`) đã được gộp vào `logs/server-legacy.log`.
