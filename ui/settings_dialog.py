from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QComboBox
)
from PySide6.QtCore import Qt, QThread, Signal

from .theme import COLORS


class _ConnectionTester(QThread):
    """后台线程测试连接，避免阻塞 UI"""
    finished = Signal(bool, str, list)  # success, message, models

    def __init__(self, client):
        super().__init__()
        self.client = client

    def run(self):
        ok, msg, models = self.client.check_connection()
        self.finished.emit(ok, msg, models)


class SettingsDialog(QDialog):
    """设置对话框 —— 修改服务器地址 & 选择模型"""

    def __init__(self, client, current_url: str, current_model: str = "", parent=None):
        super().__init__(parent)
        self._client = client
        self._current_model = current_model
        self._available_models = []
        self._tester = None

        self.setWindowTitle("设置")
        self.setFixedSize(520, 360)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(12)

        # 标题
        title = QLabel("服务器连接")
        title.setStyleSheet(f"font-size: 18px; font-weight: 600; color: {COLORS['header_text']};")
        layout.addWidget(title)

        # 说明
        desc = QLabel("输入 Ollama 服务的地址：")
        desc.setStyleSheet(f"font-size: 13px; color: {COLORS['text_secondary']};")
        layout.addWidget(desc)

        # 地址输入框
        self.url_input = QLineEdit(current_url)
        self.url_input.setPlaceholderText("http://192.168.1.100:11434")
        self.url_input.selectAll()
        self.url_input.setMinimumHeight(40)
        self.url_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: #FFFFFF;
                border: 2px solid #D0DCE8;
                border-radius: 10px;
                padding: 8px 14px;
                font-size: 15px;
                color: #1C2E4A;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            }}
            QLineEdit:focus {{
                border-color: #5B9BFF;
            }}
            QLineEdit::placeholder {{
                color: #9AABBF;
            }}
        """)
        layout.addWidget(self.url_input)

        # 模型选择（测试连接后填充）
        model_label = QLabel("选择模型（可选，留空使用默认）：")
        model_label.setStyleSheet(f"font-size: 13px; color: {COLORS['text_secondary']};")
        layout.addWidget(model_label)

        self.model_combo = QComboBox()
        self.model_combo.setMinimumHeight(36)
        self.model_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: #FFFFFF;
                border: 2px solid #D0DCE8;
                border-radius: 10px;
                padding: 6px 14px;
                font-size: 14px;
                color: #1C2E4A;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            }}
            QComboBox:hover {{
                border-color: #B0C8E0;
            }}
            QComboBox:focus {{
                border-color: #5B9BFF;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 28px;
            }}
            QComboBox QAbstractItemView {{
                background-color: #FFFFFF;
                border: 1px solid #D6E2F0;
                border-radius: 8px;
                padding: 4px;
                selection-background-color: #E3EDFA;
                selection-color: #1C2E4A;
            }}
        """)
        layout.addWidget(self.model_combo)

        # 状态提示
        self.status_label = QLabel("点击「测试连接」获取可用模型列表")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet(f"font-size: 12px; color: {COLORS['text_secondary']};")
        self.status_label.setMinimumHeight(18)
        layout.addWidget(self.status_label)

        # 按钮行
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        btn_layout.addStretch()

        self.test_btn = QPushButton("测试连接")
        self.test_btn.setCursor(Qt.PointingHandCursor)
        self.test_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #E3EDFA;
                color: #3A5A80;
                border: none;
                border-radius: 10px;
                padding: 8px 20px;
                font-size: 14px;
                font-weight: 500;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            }}
            QPushButton:hover {{
                background-color: #D6E4F5;
            }}
            QPushButton:disabled {{
                background-color: #E8EFF8;
                color: #9AABBF;
            }}
        """)
        self.test_btn.clicked.connect(self._test_connection)
        btn_layout.addWidget(self.test_btn)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: #6B7D9E;
                border: 1px solid #D6E2F0;
                border-radius: 10px;
                padding: 8px 20px;
                font-size: 14px;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            }}
            QPushButton:hover {{
                background-color: #E3EDFA;
            }}
        """)
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("保存")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #5B9BFF;
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
                padding: 8px 24px;
                font-size: 14px;
                font-weight: 600;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
            }}
            QPushButton:hover {{
                background-color: #4A8AE6;
            }}
        """)
        self.save_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.save_btn)

        layout.addLayout(btn_layout)
        layout.addStretch(0)

    def closeEvent(self, event):
        """X 按钮关闭时 reject 对话框（仅当对话框尚未被 accept/reject 时）"""
        if self.result() == 0:
            self.reject()
        super().closeEvent(event)

    def _test_connection(self):
        url = self.url_input.text().strip()
        if not url:
            self.status_label.setText("请输入服务器地址")
            self.status_label.setStyleSheet("font-size: 12px; color: #D65A5A;")
            return

        self.status_label.setText("正在测试连接...")
        self.status_label.setStyleSheet("font-size: 12px; color: #6B7D9E;")
        self.test_btn.setEnabled(False)
        self.model_combo.clear()
        self.model_combo.addItem("(使用默认模型)", "")

        # 用临时客户端测试新地址
        from core.api_client import OllamaClient
        tester = OllamaClient(url)

        # 后台线程执行，避免 UI 卡顿
        self._tester = _ConnectionTester(tester)
        self._tester.finished.connect(self._on_test_result)
        self._tester.start()

    def _on_test_result(self, ok: bool, msg: str, models: list):
        self.test_btn.setEnabled(True)
        if ok:
            self.status_label.setText(msg)
            self.status_label.setStyleSheet("font-size: 12px; color: #4CAF50;")
            self._available_models = models
            # 填充模型下拉
            selected_idx = 0
            for m in models:
                name = m.get("name", "?")
                self.model_combo.addItem(name, name)
                if name == self._current_model:
                    selected_idx = self.model_combo.count() - 1
            self.model_combo.setCurrentIndex(selected_idx)
        else:
            self.status_label.setText(msg)
            self.status_label.setStyleSheet("font-size: 12px; color: #D65A5A;")

    def get_url(self) -> str:
        return self.url_input.text().strip()

    def get_model(self) -> str:
        return self.model_combo.currentData() or ""
