import time
from collections import deque

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QFrame,
)
from proto import build_cmd, parse_err


class MonitorScreen(QWidget):
    """Proctor console: live submission progress, countdown, early-end control.

    Entered when a non-contestant owner starts their room. The proctor never
    sees the question content — only member names and submission state.
    """

    def __init__(self, app_state, net, goto_callback, parent=None):
        super().__init__(parent)
        self.app_state = app_state
        self.net = net
        self.goto = goto_callback
        self.pending_cmds = deque()
        self.members = []
        self.submitted = set()
        self.end_ts = 0
        self.finishing = False

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 32, 40, 36)
        layout.setSpacing(18)

        # Header
        header = QHBoxLayout()
        self.lbl_title = QLabel("GIÁM THỊ PHÒNG THI")
        self.lbl_title.setProperty("heading", "true")
        self.lbl_badge = QLabel("Giám thị")
        self.lbl_badge.setStyleSheet(
            "background-color: #fef3c7; color: #b45309; padding: 4px 12px; "
            "border-radius: 9999px; font-weight: 700; font-size: 12px;"
        )
        header.addWidget(self.lbl_title)
        header.addSpacing(8)
        header.addWidget(self.lbl_badge)
        header.addStretch()
        layout.addLayout(header)

        # Room info + countdown row
        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        info_card = QFrame()
        info_card.setProperty("card", "true")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(24, 18, 24, 18)
        info_layout.setSpacing(6)
        self.lbl_room = QLabel("Phòng: ...")
        self.lbl_room.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        self.lbl_progress = QLabel("Đã nộp: 0/0")
        self.lbl_progress.setStyleSheet("font-size: 14px; font-weight: 600; color: #475569;")
        info_layout.addWidget(self.lbl_room)
        info_layout.addWidget(self.lbl_progress)
        top_row.addWidget(info_card, stretch=1)

        timer_card = QFrame()
        timer_card.setProperty("card", "true")
        timer_layout = QVBoxLayout(timer_card)
        timer_layout.setContentsMargins(24, 18, 24, 18)
        timer_layout.setSpacing(4)
        lbl_cap = QLabel("THỜI GIAN CÒN LẠI")
        lbl_cap.setAlignment(Qt.AlignCenter)
        lbl_cap.setStyleSheet("font-size: 11px; font-weight: 700; color: #64748b;")
        self.lbl_clock = QLabel("--:--")
        self.lbl_clock.setAlignment(Qt.AlignCenter)
        self.lbl_clock.setStyleSheet("font-size: 34px; font-weight: 900; color: #0f172a;")
        timer_layout.addWidget(lbl_cap)
        timer_layout.addWidget(self.lbl_clock)
        top_row.addWidget(timer_card)

        layout.addLayout(top_row)

        # Members card
        members_box = QFrame()
        members_box.setProperty("card", "true")
        m_layout = QVBoxLayout(members_box)
        m_layout.setContentsMargins(24, 20, 24, 20)
        m_layout.setSpacing(10)
        self.lbl_members_count = QLabel("Thí sinh (0)")
        self.lbl_members_count.setStyleSheet("font-size: 14px; font-weight: 700; color: #1e293b;")
        m_layout.addWidget(self.lbl_members_count)

        self.lst_members = QListWidget()
        self.lst_members.setStyleSheet(
            "QListWidget { background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 6px; } "
            "QListWidget::item { padding: 9px 14px; border-bottom: 1px solid #e2e8f0; color: #1e293b; font-size: 13px; font-weight: 600; }"
        )
        m_layout.addWidget(self.lst_members)
        layout.addWidget(members_box, stretch=1)

        # Actions
        actions = QHBoxLayout()
        note = QLabel("Phòng tự kết thúc khi hết giờ hoặc khi tất cả thí sinh đã nộp.")
        note.setStyleSheet("font-size: 12px; color: #94a3b8;")
        self.btn_end = QPushButton("⏹ KẾT THÚC THI SỚM")
        self.btn_end.setStyleSheet(
            "background-color: #dc2626; color: white; font-weight: 800; font-size: 13px; "
            "border-radius: 8px; padding: 10px 18px;"
        )
        self.btn_end.setFixedHeight(44)
        self.btn_end.clicked.connect(self.do_end_room)
        actions.addWidget(note, stretch=1)
        actions.addWidget(self.btn_end)
        layout.addLayout(actions)

    def on_enter(self):
        self.pending_cmds.clear()
        mon = self.app_state.monitor or {}
        self.members = list(mon.get("members", []))
        self.submitted = set()
        self.finishing = False
        self.end_ts = time.time() + int(mon.get("sec", 0))
        self.btn_end.setEnabled(True)

        self.lbl_room.setText(
            "Phòng #%d: %s — %s câu hỏi"
            % (mon.get("rid", 0), mon.get("name", ""), mon.get("n", "?"))
        )
        self._refresh_members()
        self._tick()
        self.timer.start()

    def on_leave(self):
        self.timer.stop()
        self.pending_cmds.clear()

    def _tick(self):
        remain = int(self.end_ts - time.time())
        if self.finishing:
            self.lbl_clock.setText("--:--")
            return
        if remain <= 0:
            self.lbl_clock.setText("00:00")
            self.lbl_clock.setStyleSheet("font-size: 34px; font-weight: 900; color: #64748b;")
            return
        mm, ss = divmod(remain, 60)
        hh, mm = divmod(mm, 60)
        text = "%02d:%02d" % (mm, ss) if hh == 0 else "%02d:%02d:%02d" % (hh, mm, ss)
        self.lbl_clock.setText(text)
        color = "#dc2626" if remain <= 60 else "#0f172a"
        self.lbl_clock.setStyleSheet("font-size: 34px; font-weight: 900; color: %s;" % color)

    def _refresh_members(self):
        self.lst_members.clear()
        self.lbl_members_count.setText("Thí sinh (%d)" % len(self.members))
        done = 0
        for u in self.members:
            is_done = u in self.submitted
            done += 1 if is_done else 0
            item = QListWidgetItem(("%s — Đã nộp ✓" % u) if is_done else ("%s — Đang làm bài…" % u))
            if is_done:
                item.setForeground(QColor("#059669"))
            else:
                item.setForeground(QColor("#64748b"))
            self.lst_members.addItem(item)
        self.lbl_progress.setText("Đã nộp: %d/%d thí sinh" % (done, len(self.members)))

    def do_end_room(self):
        reply = QMessageBox.question(
            self,
            "Xác nhận kết thúc",
            "Kết thúc phòng thi ngay bây giờ?\nBài của tất cả thí sinh sẽ được nộp và chấm điểm.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        self.btn_end.setEnabled(False)
        self.pending_cmds.append("END_ROOM")
        self.net.send(build_cmd("END_ROOM", self.app_state.token, self.app_state.monitor.get("rid", 0)))

    def on_response(self, payload: str):
        if not self.pending_cmds:
            return
        cmd = self.pending_cmds.popleft()
        if payload.startswith("ERR|"):
            self.btn_end.setEnabled(True)
            _, friendly_msg = parse_err(payload)
            QMessageBox.warning(self, "Thông báo lỗi", friendly_msg)
            return
        if cmd == "END_ROOM" and payload.startswith("OK"):
            self.finishing = True

    def handle_event(self, payload: str):
        parts = payload.split("|")
        if len(parts) < 3:
            return
        evt_type = parts[1]
        evt_rid = int(parts[2]) if parts[2].isdigit() else -1
        mon = self.app_state.monitor or {}
        if evt_rid != mon.get("rid", -1):
            return

        if evt_type == "SUBMITTED" and len(parts) >= 4:
            user = parts[3]
            if user in self.members and user not in self.submitted:
                self.submitted.add(user)
                self._refresh_members()

        elif evt_type == "ROOM_FINISHED":
            self.finishing = True
            self.app_state.last_result = {
                "score": 0,
                "total": mon.get("n", 0),
                "rank": "-",
                "rid": mon.get("rid", 0),
                "mode": "room",
                "proctor": True,
            }
            self.app_state.monitor = {}
            self.goto("result")
