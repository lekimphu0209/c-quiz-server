# Clean light theme for PyQt5 Quiz Client
# Palette: Tailwind Slate (light) / Indigo / Emerald / Amber / Rose

LIGHT_STYLE = """
/* Global defaults */
QWidget {
    background-color: #f1f5f9;
    color: #0f172a;
    font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
    font-size: 13px;
    selection-background-color: #c7d2fe;
    selection-color: #1e1b4b;
}

/* Window & StackedWidget */
QMainWindow, QStackedWidget {
    background-color: #f1f5f9;
}

/* Card Containers & Panels */
QFrame[card="true"], QGroupBox {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px;
}

QGroupBox {
    font-weight: bold;
    font-size: 14px;
    margin-top: 14px;
    padding-top: 24px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 16px;
    color: #4f46e5;
    background-color: transparent;
}

/* Headings and Labels */
QLabel {
    background-color: transparent;
    color: #0f172a;
}

QLabel[heading="true"] {
    font-size: 22px;
    font-weight: 800;
    color: #0f172a;
}

QLabel[subheading="true"] {
    font-size: 14px;
    color: #64748b;
}

QLabel[error="true"] {
    color: #dc2626;
    font-size: 12px;
    font-weight: 600;
}

/* Buttons */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #6366f1);
    color: #ffffff;
    font-weight: 600;
    font-size: 13px;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    min-height: 22px;
}

QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #818cf8);
}

QPushButton:pressed {
    background: #3730a3;
}

QPushButton:disabled {
    background: #e2e8f0;
    color: #94a3b8;
}

/* Secondary / Ghost button */
QPushButton[secondary="true"] {
    background: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
}

QPushButton[secondary="true"]:hover {
    background: #f1f5f9;
    border-color: #94a3b8;
}

/* Danger Button */
QPushButton[danger="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #dc2626, stop:1 #ef4444);
}

QPushButton[danger="true"]:hover {
    background: #f87171;
}

/* Success Button */
QPushButton[success="true"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #10b981);
}

QPushButton[success="true"]:hover {
    background: #34d399;
}

/* Inputs */
QLineEdit, QSpinBox, QComboBox {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    color: #0f172a;
    min-height: 20px;
}

QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1px solid #6366f1;
    background-color: #f8fafc;
}

/* ComboBox dropdown */
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border-left: 1px solid #e2e8f0;
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
}

QComboBox::down-arrow {
    width: 0;
    height: 0;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #64748b;
}

/* SpinBox small arrow buttons */
QSpinBox::up-button {
    subcontrol-position: top right;
    width: 18px;
    border-left: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    border-top-right-radius: 8px;
    background: #f8fafc;
}

QSpinBox::down-button {
    subcontrol-position: bottom right;
    width: 18px;
    border-left: 1px solid #e2e8f0;
    border-bottom-right-radius: 8px;
    background: #f8fafc;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background: #eef2ff;
}

QSpinBox::up-arrow {
    width: 0;
    height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid #475569;
}

QSpinBox::down-arrow {
    width: 0;
    height: 0;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid #475569;
}

QComboBox QAbstractItemView {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    selection-background-color: #6366f1;
    selection-color: #ffffff;
    color: #0f172a;
    padding: 4px;
}

/* Tables */
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    gridline-color: #e2e8f0;
    selection-background-color: #e0e7ff;
    selection-color: #1e1b4b;
}

QTableWidget::item {
    padding: 10px;
    border-bottom: 1px solid #e2e8f0;
}

QTableWidget::item:selected {
    background-color: #e0e7ff;
}

QHeaderView::section {
    background-color: #f8fafc;
    color: #475569;
    padding: 10px;
    font-weight: 700;
    font-size: 12px;
    border: none;
    border-bottom: 2px solid #cbd5e1;
}

/* Radio buttons */
QRadioButton {
    spacing: 12px;
    color: #0f172a;
    font-size: 14px;
    padding: 8px;
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
}

QRadioButton:hover {
    border-color: #6366f1;
    background-color: #eef2ff;
}

QRadioButton:checked {
    border-color: #6366f1;
    background-color: #e0e7ff;
    font-weight: 600;
}

QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid #94a3b8;
    background: #ffffff;
}

QRadioButton::indicator:checked {
    border: 5px solid #6366f1;
    background: #ffffff;
}

/* Lists */
QListWidget {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px;
}

QListWidget::item {
    padding: 8px;
    border-radius: 6px;
    color: #0f172a;
}

QListWidget::item:hover {
    background-color: #f1f5f9;
}

QListWidget::item:selected {
    background-color: #e0e7ff;
    color: #1e1b4b;
}

/* Tabs */
QTabWidget::pane {
    border: 1px solid #e2e8f0;
    background: #ffffff;
    border-radius: 10px;
    padding: 8px;
}

QTabBar::tab {
    background: #f1f5f9;
    color: #64748b;
    padding: 10px 24px;
    font-weight: 600;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 4px;
}

QTabBar::tab:selected {
    background: #ffffff;
    color: #4f46e5;
    border-bottom: 2px solid #4f46e5;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #f1f5f9;
    width: 10px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #cbd5e1;
    min-height: 25px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #f1f5f9;
    height: 10px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #cbd5e1;
    min-width: 25px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal:hover {
    background: #94a3b8;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Scroll areas: transparent by default so card behind shows through */
QScrollArea {
    background: transparent;
    border: none;
}

/* Text areas */
QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    color: #0f172a;
}

QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #6366f1;
    background-color: #f8fafc;
}

/* CheckBox */
QCheckBox {
    spacing: 8px;
    color: #0f172a;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #94a3b8;
    border-radius: 4px;
    background: #ffffff;
}

QCheckBox::indicator:hover {
    border-color: #6366f1;
}

QCheckBox::indicator:checked {
    background: #6366f1;
    border-color: #6366f1;
}

/* Progress bar (default accent; screens may override chunk color) */
QProgressBar {
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    text-align: center;
    background-color: #f1f5f9;
    color: #0f172a;
    font-weight: bold;
    height: 20px;
}

QProgressBar::chunk {
    background-color: #6366f1;
    border-radius: 5px;
}

/* Tooltips */
QToolTip {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 10px;
}

/* Status bar */
QStatusBar {
    background-color: #f8fafc;
    color: #64748b;
    border-top: 1px solid #e2e8f0;
}

QStatusBar::item {
    border: none;
}

/* Dialogs */
QDialog {
    background-color: #f1f5f9;
}
"""
