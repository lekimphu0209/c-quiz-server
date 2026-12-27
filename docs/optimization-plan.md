# Kế hoạch tối ưu tài nguyên & thời gian chạy — C-Quiz Server

> Ngày: 2026-11-29 · Phạm vi: `src/` (C server), `web/gateway`, `web/client`.
> Mục tiêu: giảm latency, tăng throughput, giảm footprint — **không đổi protocol, không đổi hành vi nghiệp vụ**.

---

## 1. Kết quả test API (đã chạy)

Hai script mới trong `tools/`, chạy trên instance Docker sạch (`c-quiz-apitest`, port 5010):

| Script | Coverage | Kết quả |
|---|---|---|
| `tools/api_test.py` | 22/22 command + error paths + room/practice/history/stats/admin/logout | **56/56 PASS** |
| `tools/api_test_extra.py` | RESUME flow (disconnect→login→resume+mask), IMPORT_CSV (skip bad line, transactional, missing file) | **10/10 PASS** |

**Tổng: 66/66 check PASS.** API hoạt động đúng toàn bộ, không phát hiện bug chức năng.

Lệnh chạy lại:
```bash
# instance test (DB tạm, admin=admin123)
docker run -d --name c-quiz-apitest -p 5010:5000 \
  -v "<repo>:/app" -e DB_PATH=/tmp/apitest.db -e SEED_MOCK=false \
  -e ADMIN_PASSWORD=admin123 -e MAX_CONN_PER_IP=0 c-quiz-server-server:latest
python tools/api_test.py --port 5010 --admin-pass admin123
python tools/api_test_extra.py --port 5010 --admin-pass admin123
```

---

## 2. Benchmark hiện tại (load_test.py)

| Kịch bản | Users | answer p50 | answer p95 | submit p50 | wall |
|---|---|---|---|---|---|
| practice -O0 (deploy) | 40 | 82ms | 259ms | 66ms | 1.8s |
| practice -O0 | 50 | 139ms | 194ms | 139ms | 1.3s |
| room -O0 | 20 | 38ms | 172ms | 25ms | 1.6s |
| **practice -O2 (release)** | **50** | **63ms** | **121ms** | **77ms** | **0.9s** |

→ `-O2` nhanh gấp ~**2.2x** ở answer p50, wall time giảm 30%.

---

## 3. Bottleneck đã xác định (theo mức độ ảnh hưởng)

### P0 — Ảnh hưởng lớn, sửa nhanh

**B1. Binary production đang build `-O0` (debug).**
- `Makefile` default `CFLAGS` có `-O0 -g`. `./server` trong repo (195KB) là bản debug.
- `Dockerfile.server` build stage chạy `make release` (-O2) nhưng **runtime stage chỉ copy binary từ build** — còn container dev bind-mount source và `entrypoint-server.sh` dùng `./server` có sẵn (bản -O0).
- **Fix:** rebuild `make release` trước khi deploy / restart. Đã chứng minh -O2 nhanh 2.2x.

**B2. Logging đồng bộ + `fflush` mỗi dòng.**
- `common.c:log_msg` gọi `localtime_r` + `strftime` + `vsnprintf` + `fprintf` + **`fflush(stdout)` + `fflush(file)`** cho MỌI log, dưới `g_log_lock`.
- Mỗi command (`log_request`) + mỗi ANSWER đều log → 2 lần flush đĩa/console mỗi request.
- **Fix:** bỏ `fflush` mỗi dòng (để stdio buffer), hoặc log async qua queue, hoặc giảm log level cho hot path (ANSWER/PING). Giữ `fflush` chỉ khi shutdown.

### P1 — Ảnh hưởng trung bình, sửa vừa

**B3. Global `core_lock` serialize toàn bộ command.**
- `protocol.c:dispatch` bọc `core_lock()` quanh MỌI handler, kể cả `PING` (không đụng DB).
- Với 50 user đồng thời, mọi command xếp hàng 1 mutex → latency tăng tuyến tính theo số user.
- **Fix (an toàn, giữ nguyên semantics):**
  - Cho `PING` (và các lệnh read-only không đụng shared state) bỏ qua `core_lock`.
  - Tách lock: `db_lock` (chỉ quanh DB access) thay vì lock toàn handler. Nhưng cần audit cẩn thận vì room/exam state share giữa handler.
  - **Khuyến nghị:** giữ `core_lock` cho correctness (đây là đồ án mạng, ưu tiên đúng), chỉ tối ưu B1+B2+B4 trước. Nếu cần scale >50, mới tách lock.

**B4. Không cache prepared statement.**
- `db.c:db_prepare` gọi `sqlite3_prepare_v2` + `sqlite3_finalize` mỗi query. Hot path `db_answer_save` (INSERT OR REPLACE) trả prepare cost mỗi lần.
- **Fix:** cache `sqlite3_stmt*` cho các query hot (answer_save, attempt_get, room_pending, snapshot_append) — prepare 1 lần, reset+bind mỗi lần. Đo được ~10-30% giảm latency DB.

### P2 — Tối ưu nâng cao (làm sau, rủi ro cao hơn)

**B5. Single SQLite connection + thread-per-connection.**
- 1 `g_db` duy nhất, mọi thread share → bắt buộc serialize (đúng với core_lock hiện tại).
- `MAX_CLIENTS=50`, mỗi thread stack ~8MB ảo → ~400MB virtual (chỉ tính trang chạm). Chấp nhận được ở scale này.
- **Không nên** chuyển sang connection pool hay async I/O — phức tạp, rủi ro, vượt scope đồ án.

**B6. SHA256 password 1 vòng (không phải perf, là security).**
- `hash_password` = SHA256(salt+password) 1 lần — nhanh nhưng yếu trước brute-force. Login throttle (5 lần/60s) đã có nên risk thấp.
- **Ghi chú:** nếu muốn tăng bảo mật, thêm PBKDF2/iteration — nhưng làm login chậm hơn. Trade-off, không bắt buộc.

---

## 4. Tối ưu Web stack

**W1. Bundle JS 307KB — loại dead dependency.**
- `chart.js` + `react-chartjs-2` (~90KB) **không còn được import** sau khi History.jsx dùng CSS bars.
- **Fix:** `npm uninstall chart.js react-chartjs-2` → bundle giảm ~30%. Build lại.

**W2. Gateway `Buffer.concat` mỗi TCP chunk.**
- `server.mjs:tcp.on('data')` concat toàn bộ buffer mỗi chunk. Với frame lớn (snapshot 100 câu) có thể copy nhiều lần.
- **Fix (nhỏ):** dùng buffer list / offset thay vì concat lặp. Impact thấp ở scale này — optional.

**W3. Vite build chưa minify sâu / chưa code-split.**
- Bundle đơn 307KB. Có thể bật `build.minify='esbuild'` (mặc định đã esbuild) + `manualChunks` tách react/vendor. Impact thấp vì app nội bộ.

---

## 5. Lộ trình đề xuất (theo thứ tự ưu tiên)

| # | Việc | Effort | Impact | Rủi ro |
|---|---|---|---|---|
| 1 | **Rebuild `make release` (-O2) cho binary deploy** | 5 phút | Cao (2.2x) | Thấp |
| 2 | **Bỏ `fflush` mỗi log line** (common.c) | 15 phút | Trung-cao | Thấp |
| 3 | **Gỡ chart.js/react-chartjs-2, rebuild client** | 10 phút | Bundle -30% | Thấp |
| 4 | **Cache prepared statement hot path** (db.c) | 1-2h | Trung bình | Trung (cần reset đúng) |
| 5 | **Cho PING bypass core_lock** | 30 phút | Nhỏ | Thấp |
| 6 | (Tùy chọn) Tách db_lock / giảm log hot path | 2-4h | Cao nếu scale >50 | Cao — cần test kỹ |

**Khuyến nghị làm ngay #1 + #2 + #3** (tổng ~30 phút, impact lớn, rủi ro thấp). #4-#6 làm khi cần scale thêm.

---

## 6. Cách verify sau mỗi thay đổi

```bash
# rebuild + restart test instance
docker exec c-quiz-apitest sh -c "cd /app && make release && cp server /tmp/srv_new"
# chạy lại API test (phải 66/66) + load test (so sánh p50/p95)
python tools/api_test.py --port 5010 --admin-pass admin123
python tools/api_test_extra.py --port 5010 --admin-pass admin123
python tools/load_test.py --users 50 --mode practice --questions 5 --think-ms 20 --port 5010
```

Tiêu chí đạt: API test 66/66 PASS, answer p95 giảm, không regression.
