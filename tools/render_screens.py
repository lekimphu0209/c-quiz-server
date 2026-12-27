"""Render all GUI screens to PNG screenshots without a display.

Runs Qt offscreen, instantiates each screen with a fake NetThread and
sample data, then grabs the widget into docs/screenshots/NN-name.png.

Usage:  python tools/render_screens.py
"""

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

GUI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gui")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "screenshots")
sys.path.insert(0, os.path.abspath(GUI_DIR))
os.makedirs(OUT_DIR, exist_ok=True)

from PyQt5.QtWidgets import QApplication  # noqa: E402
from PyQt5.QtCore import Qt  # noqa: E402

from styles import LIGHT_STYLE  # noqa: E402
from state import AppState  # noqa: E402
from screens import (  # noqa: E402
    LoginScreen,
    DashboardScreen,
    LobbyScreen,
    WaitingScreen,
    ExamScreen,
    ResultScreen,
    HistoryScreen,
    AdminScreen,
)

W, H = 1050, 720


class FakeNet:
    """Stand-in for NetThread: swallows sends, reports connected."""

    def __init__(self):
        self.sent = []

    def send(self, payload: str):
        self.sent.append(payload)

    def is_connected(self) -> bool:
        return True


def noop_goto(name: str):
    pass


def grab(widget, filename: str):
    widget.resize(W, H)
    widget.show()
    app.processEvents()
    pix = widget.grab()
    path = os.path.join(OUT_DIR, filename)
    pix.save(path, "PNG")
    print("wrote", path)
    widget.hide()


app = QApplication(["render", "-platform", "offscreen"])
app.setStyleSheet(LIGHT_STYLE)

state = AppState()
state.token = "tok_demo"
state.username = "admin"
state.role = "admin"

net = FakeNet()

# ---------------------------------------------------------------- 01 login
s = LoginScreen(state, net, noop_goto)
s.ed_ip.setText("127.0.0.1")
s.ed_port.setText("5001")
s.update_connection_status()
grab(s, "01-login.png")

# ------------------------------------------------------------ 02 dashboard
s = DashboardScreen(state, net, noop_goto)
s.on_enter()
grab(s, "02-dashboard.png")

# ---------------------------------------------------------------- 03 lobby
s = LobbyScreen(state, net, noop_goto)
s.on_enter()
s.pending_cmds.append("LIST_ROOMS")
s.on_response(
    "OK|"
    "1:Thi giua ky Lap trinh mang:admin:WAITING:20:1800:3|"
    "2:On tap C co ban:student01:RUNNING:10:600:5|"
    "3:Kiem tra cuoi ky He dieu hanh:admin:FINISHED:15:900:8|"
    "4:Quiz socket nang cao:student02:FINISHED:25:1200:12"
)
grab(s, "03-lobby.png")

# -------------------------------------------------------------- 04 waiting
state.room_id = 1
state.room_name = "Thi giua ky Lap trinh mang"
state.room_owner = "admin"
state.room_meta = {
    "n": 20,
    "sec": 1800,
    "diff": "easy:5,medium:10,hard:5",
    # chu phong la giam thi mac dinh — khong nam trong danh sach thi sinh
    "members": ["student01", "student02", "student03"],
}
s = WaitingScreen(state, net, noop_goto)
s.on_enter()
grab(s, "04-waiting.png")

# ----------------------------------------------------------------- 05 exam
questions = [
    {"qid": 1, "content": "TCP hoat dong o tang nao cua mo hinh OSI?",
     "opt_a": "Tang ung dung", "opt_b": "Tang giao van (Transport)",
     "opt_c": "Tang mang (Network)", "opt_d": "Tang lien ket du lieu",
     "difficulty": "easy"},
    {"qid": 2, "content": "Cong mac dinh cua giao thuc HTTP la?",
     "opt_a": "21", "opt_b": "25", "opt_c": "80", "opt_d": "443",
     "difficulty": "easy"},
    {"qid": 3, "content": "Tham so backlog cua listen() nghia la gi?",
     "opt_a": "So byte toi da moi goi", "opt_b": "So ket noi cho toi da trong hang doi",
     "opt_c": "Thoi gian timeout giay", "opt_d": "So thread toi da",
     "difficulty": "medium"},
    {"qid": 4, "content": "Vi sao nen dung snprintf thay sprintf trong C?",
     "opt_a": "Nhanh hon", "opt_b": "Tran tran bo nho dem (buffer overflow)",
     "opt_c": "De doc hon", "opt_d": "Tuong thich C++",
     "difficulty": "medium"},
    {"qid": 5, "content": "Dereference con tro NULL dan toi dieu gi?",
     "opt_a": "Chuong trinh chay cham", "opt_b": "Loi bien dich",
     "opt_c": "Segmentation fault / crash", "opt_d": "Khong co gi xay ra",
     "difficulty": "hard"},
]
state.exam = {
    "rid": 1, "n": 5, "sec": 1523,
    "questions": questions,
    "answers": [-1, 0, 2, -1, -1, -1],  # q1=A answered, q2=C answered
    "mode": "room",
}
s = ExamScreen(state, net, noop_goto)
s.on_enter()
s.matrix.set_answered(1, True)
s.matrix.set_answered(2, True)
s._update_progress_label()
grab(s, "05-exam.png")

# ---------------------------------------------------------------- 06 result
state.last_result = {"score": 8, "total": 10, "rank": "1", "rid": 3, "mode": "room"}
s = ResultScreen(state, net, noop_goto)
s.on_enter()
s.pending_cmds.append("ROOM_RESULT")
s.on_response(
    "OK|10|"
    "1:admin:8:1761432000|"
    "2:student01:7:1761432100|"
    "3:student02:5:1761432300"
)
grab(s, "06-result.png")

# --------------------------------------------------------------- 07 history
s = HistoryScreen(state, net, noop_goto)
s.on_enter()
s.pending_cmds.append("HISTORY")
s.on_response(
    "OK|"
    "101:1761433000:room:Thi giua ky Lap trinh mang:8:10|"
    "100:1761350000:practice:Luyen tap ca nhan:4:5|"
    "99:1761200000:room:Kiem tra cuoi ky He dieu hanh:9:15|"
    "98:1761100000:practice:Luyen tap ca nhan:5:5"
)
s.pending_cmds.append("STATS")
s.on_response("OK|35|7280|40|104|38|75|18|52|net:45/98,c:32/77,os:19/56")
grab(s, "07-history.png")

# ----------------------------------------------------------------- 08 admin
s = AdminScreen(state, net, noop_goto)
s.on_enter()
s.pending_cmds.append("LIST_QUESTIONS")
s.on_response(
    "OK|"
    "1:TCP hoat dong o tang nao cua mo hinh OSI?:2:easy:net|"
    "2:Cong mac dinh cua HTTP la?:2:easy:net|"
    "3:Dia chi IPv4 dai bao nhieu bit?:1:easy:net|"
    "4:Ham nao tao socket trong POSIX?:0:easy:net|"
    "5:Ham htonl() dung de lam gi?:0:medium:net|"
    "6:UDP khac TCP o diem nao?:1:medium:net|"
    "7:Tham so backlog cua listen() nghia la gi?:1:medium:net|"
    "14:Vi sao nen dung snprintf thay sprintf?:1:medium:c|"
    "15:Dereference con tro NULL gay ra?:2:medium:c|"
    "22:Cu phap fork() tra ve gi trong tien trinh con?:0:hard:os"
)
s.pending_cmds.append("STATS")
s.on_response("OK|35|7280|40|104|38|75|18|52|net:45/98,c:32/77,os:19/56")
grab(s, "08-admin.png")

# --------------------------------------------------------------- 09 monitor
from screens import MonitorScreen  # noqa: E402
state.monitor = {
    "rid": 1, "n": 20, "sec": 1800,
    "members": ["student01", "student02", "student03"],
    "name": "Thi giua ky Lap trinh mang",
}
s = MonitorScreen(state, net, noop_goto)
s.on_enter()
s.handle_event("EVT|SUBMITTED|1|student01")
grab(s, "09-monitor.png")

print("done ->", os.path.abspath(OUT_DIR))
