# Nhật ký thay đổi báo cáo LaTeX (`IT4062` — Nhóm 8)

Dự án Overleaf duy nhất (không tạo bản `v1`/`v2`/`v3`):
- URL: https://www.overleaf.com/project/6b3130b75f850f8dffa73858
- Tên dự án: `IT4062_QuizServer_Nhom8`
- Trình biên dịch: `pdfLaTeX`, `TeX Live 2026`, tệp chính `DoAn.tex` (Overleaf Free)
- NotebookLM nguồn đối chiếu (1-1): https://notebook.google.com/notebook/3fae05b2-bfbe-4850-a090-d0faf8cd7089

## v05 — 2026-12-27 (Loại bỏ hoàn toàn PyQt5 + vẽ lại toàn bộ sơ đồ UML đen trắng chuẩn IT4125)
- Lưu bản snapshot tại `history/v05_uml_web_only_tex.zip`.
- Loại bỏ toàn bộ tham chiếu `PyQt5`, `noVNC`, `client-gui`, `:6080`, `QThread`, `matplotlib`, `pyqt5_docs`, `gui/` khỏi tất cả tệp `.tex`/`.bib` (giữ `8` tài liệu IEEE đối chiếu NotebookLM `3fae05b2-bfbe-4850-a090-d0faf8cd7089`).
- Xóa ảnh PyQt5 và sơ đồ màu cũ trong `figures/`; thay bằng `17` sơ đồ đen trắng chuẩn UML `IT4125`: `uc_00`--`uc_03`, `act_01`--`act_05`, `arch_01`--`arch_02`, `fig_er_diagram` (đủ `7` bảng SQLite), `fig_state_machine`, `fig_concurrency`, `fig_docker` (`2` container trên mạng `quiz-net`), `fig_frame_ping`, `fig_load_latency`.
- Sửa toàn bộ đường cắt chéo mũi tên trong `uc_00`--`uc_03`, `act_01`--`act_02` và thêm ký hiệu `⊗` (flow final) cho nhánh lỗi.

## v04 — 2026-12-27 (Tái cấu trúc 100% đúng 6 chương template ĐATN SOICT + số liệu đo tải live mới)
- Lưu bản 8 chương cũ tại `history/v03_8ch_backup.zip` và bản 6 chương này tại `history/v04_datn6_tex.zip`.
- Tái cấu trúc hoàn toàn theo đúng 6 chương của `IT4125/docs/DATN/latex_soict_it4125/DoAn.tex`:
  - `0_2_Loi_cam_on.tex`, `0_3_Tom_tat_noi_dung.tex` (viết lại hoàn toàn, bỏ câu trích `26/12/2026` từ Word).
  - `1_Gioi_thieu.tex` — CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI
  - `2_Khao_sat.tex` — CHƯƠNG 2. KHẢO SÁT VÀ PHÂN TÍCH YÊU CẦU (so sánh giải pháp, 22 tính năng/38đ, 2 sơ đồ Use Case, 12 bảng đặc tả `UC-01`–`UC-12`, NFR)
  - `3_Cong_nghe.tex` — CHƯƠNG 3. NỀN TẢNG LÝ THUYẾT VÀ CÔNG NGHỆ SỬ DỤNG
  - `4_Ket_qua_thuc_nghiem.tex` — CHƯƠNG 4. PHÂN TÍCH THIẾT KẾ, TRIỂN KHAI VÀ ĐÁNH GIÁ HỆ THỐNG (kiến trúc, giao thức, DB, 7 sơ đồ luồng/trạng thái/trình tự, giao diện Web React thật + PyQt5, Docker, kiểm thử & đo tải `27/12/2026`)
  - `5_Giai_phap_dong_gop.tex` — CHƯƠNG 5. CÁC GIẢI PHÁP VÀ ĐÓNG GÓP NỔI BẬT (5 giải pháp, lỗi thực tế khi chạy Docker, phân công 22 tính năng/38đ)
  - `6_Ket_luan.tex` — CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
- Thay toàn bộ số liệu đo tải cũ `26/12/2026` bằng **số liệu chạy thật `load_test.py` ngày `27/12/2026`** trên Docker `c-quiz-server` và vẽ lại `figures/fig_load_latency.png`.
- Đồng bộ 1-1 `9` tài liệu tham khảo IEEE với NotebookLM `3fae05b2-bfbe-4850-a090-d0faf8cd7089`.

## v03 — 2026-12-27 (Ảnh Web React thật + sửa ERR|LOCKED + TÀI LIỆU THAM KHẢO in hoa)
- Lưu tại `history/v03_8ch_backup.zip`.

## v02 — 2026-12-27 (Chuyển chuẩn template SOICT 13pt + 8 sơ đồ Use Case/luồng + NotebookLM)
- Lưu tại `history/v02_fast_tex.zip`.

## v01 — 2026-12-27 (Chuyển đổi lần đầu từ `bao-cao-btl.docx`)
- Lưu tại `history/v01_tex_only.zip`.
