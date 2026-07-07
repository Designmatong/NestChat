from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QTextEdit, QScrollArea, QLabel,
    QFrame, QSizePolicy, QMessageBox, QDialog,
    QListWidget, QListWidgetItem, QMenu, QSplitter,
    QAbstractItemView,
)
from PySide6.QtCore import QEvent, Qt, QTimer, QThread, Signal
from PySide6.QtGui import QAction

from core.config import Config
from core.history import ChatHistory
from core.api_client import OllamaClient
from core.logger import get_logger
from ui.theme import COLORS, get_stylesheet
from ui.settings_dialog import SettingsDialog
from ui.widgets import MessageBubble

import traceback
from datetime import datetime

_log = get_logger(__name__)

# 输入长度上限（字符数）
MAX_INPUT_LENGTH = 8192


class ConnectionChecker(QThread):
    """后台线程 —— 静默检测服务器连接状态"""
    result_ready = Signal(bool, str, list)

    def __init__(self, client):
        super().__init__()
        self.client = client

    def run(self):
        ok, msg, models = self.client.check_connection()
        self.result_ready.emit(ok, msg, models)


class StreamingWorker(QThread):
    """后台流式请求线程 —— 支持协作式取消"""
    token_received = Signal(str)
    reasoning_received = Signal(str)
    finished = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, client, messages, model=""):
        super().__init__()
        self.client = client
        self.messages = messages
        self.model = model

    def run(self):
        try:
            self.client.chat_stream(
                messages=self.messages,
                model=self.model,
                on_token=self._on_token,
                on_reasoning=self._on_reasoning,
                on_done=self._on_done,
                on_error=self._on_error,
            )
        except Exception:
            _log.exception("StreamingWorker.run 异常")
            self.error_occurred.emit(f"内部错误: {traceback.format_exc()[-200:]}")

    def _on_token(self, token):
        self.token_received.emit(token)

    def _on_reasoning(self, text):
        self.reasoning_received.emit(text)

    def _on_done(self, full_content):
        self.finished.emit(full_content)

    def _on_error(self, error):
        self.error_occurred.emit(error)

    def cancel(self):
        """请求取消当前流式生成"""
        self.client.cancel_stream()


class MainWindow(QMainWindow):
    """主聊天窗口 —— 含侧边栏历史、停止按钮、心跳检测"""

    HEARTBEAT_INTERVAL_MS = 30_000  # 30 秒

    def __init__(self, config: Config, history: ChatHistory, client: OllamaClient):
        super().__init__()
        self.config = config
        self.history = history
        self.client = client
        self.is_processing = False
        self.current_bubble = None
        self.current_reasoning = ""
        self.user_has_scrolled = False
        self._heartbeat_timer = None
        self._connection_checker = None

        self.setWindowTitle("NestChat - 本地 AI 助手")
        self.setMinimumSize(780, 600)
        self.resize(1020, 720)

        if config.window_geometry:
            try:
                self.restoreGeometry(bytes.fromhex(config.window_geometry))
            except Exception:
                pass

        self._setup_ui()
        self._check_connection()
        self._start_heartbeat()

    # ============================================================
    #  UI 构建
    # ============================================================

    def _setup_ui(self):
        self.setStyleSheet(get_stylesheet())

        central = QWidget()
        self.setCentralWidget(central)

        # ---- 使用 QSplitter：左侧边栏 + 右侧主区域 ----
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet(f"""
            QSplitter::handle {{
                background-color: {COLORS['border_light']};
            }}
        """)

        # -- 左侧历史侧边栏 --
        sidebar = self._build_sidebar()
        splitter.addWidget(sidebar)

        # -- 右侧主聊天区域 --
        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self._build_header())
        main_layout.addWidget(self._build_chat_area(), stretch=1)
        main_layout.addWidget(self._build_input_area())

        splitter.addWidget(main_area)
        splitter.setSizes([220, 800])

        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(splitter)

    def _build_sidebar(self) -> QWidget:
        """左侧对话历史列表"""
        sidebar = QFrame()
        sidebar.setFixedWidth(220)
        sidebar.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['app_bg']};
                border-right: 1px solid {COLORS['border_light']};
            }}
        """)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 12, 8, 12)
        layout.setSpacing(8)

        # 标题
        title = QLabel("📋 对话列表")
        title.setStyleSheet(f"""
            font-size: 13px; font-weight: 600; color: {COLORS['header_text']};
            padding: 0 4px;
        """)
        layout.addWidget(title)

        # 新建按钮
        new_btn = QPushButton("＋ 新建对话")
        new_btn.setCursor(Qt.PointingHandCursor)
        new_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['btn_secondary']};
                color: {COLORS['btn_secondary_text']};
                border: none;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 13px;
                font-weight: 500;
                text-align: left;
            }}
            QPushButton:hover {{
                background-color: {COLORS['btn_secondary_hover']};
            }}
        """)
        new_btn.clicked.connect(self._new_conversation)
        layout.addWidget(new_btn)

        # 对话列表
        self.conv_list = QListWidget()
        self.conv_list.setFrameShape(QFrame.NoFrame)
        self.conv_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.conv_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.conv_list.setStyleSheet(f"""
            QListWidget {{
                background-color: transparent;
                border: none;
                padding: 0;
                outline: none;
            }}
            QListWidget::item {{
                background-color: transparent;
                border-radius: 8px;
                padding: 8px 10px;
                margin: 1px 0;
                color: {COLORS['text_primary']};
                font-size: 13px;
            }}
            QListWidget::item:hover {{
                background-color: {COLORS['btn_secondary']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['btn_primary']}30;
                color: {COLORS['header_text']};
                font-weight: 500;
            }}
        """)
        self.conv_list.itemClicked.connect(self._on_conv_clicked)
        self.conv_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.conv_list.customContextMenuRequested.connect(self._on_conv_context_menu)
        layout.addWidget(self.conv_list, stretch=1)

        return sidebar

    def _build_header(self) -> QFrame:
        """顶部标题栏"""
        header = QFrame()
        header.setFixedHeight(56)
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["header_bg"]};
                border-bottom: 1px solid {COLORS["border_light"]};
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 0, 16, 0)

        self.title_label = QLabel("💬 NestChat - 本地 AI 助手")
        self.title_label.setObjectName("headerTitle")
        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        header_layout.addWidget(self.status_label)

        self.btn_settings = QPushButton("⚙")
        self.btn_settings.setObjectName("btnSettings")
        self.btn_settings.setFixedSize(36, 36)
        self.btn_settings.setCursor(Qt.PointingHandCursor)
        self.btn_settings.clicked.connect(self._open_settings)
        header_layout.addWidget(self.btn_settings)

        return header

    def _build_chat_area(self) -> QScrollArea:
        """中间聊天滚动区域"""
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.NoFrame)

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet(f"background-color: {COLORS['chat_bg']};")
        self.chat_layout = QVBoxLayout(self.scroll_content)
        self.chat_layout.setContentsMargins(0, 16, 0, 16)
        self.chat_layout.setSpacing(4)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.scroll_content)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self._on_scroll)

        return self.scroll_area

    def _build_input_area(self) -> QFrame:
        """底部输入区域"""
        input_container = QFrame()
        input_container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["app_bg"]};
                border-top: 1px solid {COLORS["border_light"]};
            }}
        """)
        input_layout = QVBoxLayout(input_container)
        input_layout.setContentsMargins(20, 12, 20, 16)

        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.input_edit = QTextEdit()
        self.input_edit.setPlaceholderText("输入消息... (Enter 发送, Shift+Enter 换行)")
        self.input_edit.setMinimumHeight(52)
        self.input_edit.setMaximumHeight(120)
        self.input_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.input_edit.installEventFilter(self)
        self.input_edit.setAcceptRichText(False)
        input_row.addWidget(self.input_edit, stretch=1)

        # 发送按钮
        self.send_btn = QPushButton("发送")
        self.send_btn.setObjectName("btnSend")
        self.send_btn.setFixedSize(72, 52)
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.clicked.connect(self._send_message)
        input_row.addWidget(self.send_btn)

        # 停止按钮 —— 仅在生成过程中可见
        self.stop_btn = QPushButton("⏹ 停止")
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setFixedSize(72, 52)
        self.stop_btn.setVisible(False)
        self.stop_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #E57373;
                color: #FFFFFF;
                border: none;
                border-radius: 12px;
                padding: 10px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: #EF5350;
            }}
        """)
        self.stop_btn.clicked.connect(self._stop_generation)
        input_row.addWidget(self.stop_btn)

        input_layout.addLayout(input_row)

        # 提示行
        hint_row = QHBoxLayout()
        hint = QLabel("Enter 发送 · Shift+Enter 换行")
        hint.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px; padding: 4px 4px 0 4px;")
        hint_row.addWidget(hint)
        hint_row.addStretch()

        self.char_count_label = QLabel("")
        self.char_count_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px; padding: 4px 4px 0 4px;")
        hint_row.addWidget(self.char_count_label)
        input_layout.addLayout(hint_row)

        # 输入长度监控
        self.input_edit.textChanged.connect(self._on_input_changed)

        return input_container

    # ============================================================
    #  侧边栏逻辑
    # ============================================================

    def _refresh_sidebar(self):
        """刷新对话列表"""
        self.conv_list.clear()
        conversations = self.history.get_conversations()
        current_id = self.history.current_id
        for conv in conversations:
            msgs = conv.get("messages", [])
            if msgs and msgs[0]["role"] == "user":
                title = msgs[0]["content"][:28]
                title = title + "..." if len(msgs[0]["content"]) > 28 else title
            else:
                title = conv.get("title", "新对话")
            item = QListWidgetItem(title)
            item.setData(Qt.UserRole, conv["id"])
            item.setToolTip(
                f"{title}\n创建: {conv.get('created_at', '?')}\n{len(msgs)} 条消息"
            )
            if conv["id"] == current_id:
                item.setSelected(True)
            self.conv_list.addItem(item)

    def _on_conv_clicked(self, item: QListWidgetItem):
        conv_id = item.data(Qt.UserRole)
        if conv_id and conv_id != self.history.current_id:
            self.history.switch_to(conv_id)
            self._load_current_conversation()

    def _on_conv_context_menu(self, pos):
        item = self.conv_list.itemAt(pos)
        if item is None:
            return
        conv_id = item.data(Qt.UserRole)
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: #FFFFFF;
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                padding: 4px;
            }}
            QMenu::item {{
                padding: 6px 24px 6px 16px;
                font-size: 13px;
                color: {COLORS['text_primary']};
                border-radius: 4px;
            }}
            QMenu::item:hover {{
                background-color: {COLORS['btn_secondary']};
            }}
        """)
        delete_action = QAction("🗑 删除对话", self)
        delete_action.triggered.connect(lambda: self._delete_conversation(conv_id))
        menu.addAction(delete_action)
        menu.exec(self.conv_list.mapToGlobal(pos))

    def _delete_conversation(self, conv_id: str):
        reply = QMessageBox.question(
            self, "确认删除", "确定要删除这个对话吗？",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            was_current = self.history.current_id == conv_id
            self.history.delete_conversation(conv_id)
            if was_current:
                self._new_conversation()
            else:
                self._refresh_sidebar()

    # ============================================================
    #  连接管理
    # ============================================================

    def _check_connection(self):
        """后台检查连接，不阻塞 UI"""
        self.status_label.setText("⏳ 正在连接...")
        self._connection_checker = ConnectionChecker(self.client)
        self._connection_checker.result_ready.connect(self._on_connection_result)
        self._connection_checker.start()

    def _on_connection_result(self, ok: bool, msg: str, models: list):
        if ok:
            self.status_label.setText(f"✅ {msg}")
        else:
            self.status_label.setText(f"⚠️ {msg}")
            QTimer.singleShot(500, self._prompt_settings_on_fail)

    def _prompt_settings_on_fail(self):
        reply = QMessageBox.question(
            self, "连接失败",
            "无法连接到服务器，是否立即设置地址？",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self._open_settings()
        else:
            self.status_label.setText("⚠️ 未连接 · 点击 ⚙ 设置服务器地址")

    def _start_heartbeat(self):
        """启动定时心跳检测连接状态"""
        self._heartbeat_timer = QTimer(self)
        self._heartbeat_timer.timeout.connect(self._heartbeat_check)
        self._heartbeat_timer.start(self.HEARTBEAT_INTERVAL_MS)

    def _heartbeat_check(self):
        """静默心跳 —— 仅在空闲时更新状态"""
        if self.is_processing:
            return
        checker = ConnectionChecker(self.client)
        checker.result_ready.connect(self._on_heartbeat_result)
        checker.start()
        # 防止被 GC 回收
        self._active_heartbeat_checker = checker

    def _on_heartbeat_result(self, ok: bool, msg: str, models: list):
        if self.is_processing:
            return
        if ok:
            self.status_label.setText(f"✅ {msg}")
        else:
            self.status_label.setText(f"⚠️ {msg}")

    # ============================================================
    #  对话管理
    # ============================================================

    def _new_conversation(self):
        self.history.new_conversation()
        self._clear_messages()
        self.title_label.setText("💬 新对话")
        self._refresh_sidebar()

    def _clear_messages(self):
        for i in range(self.chat_layout.count() - 1, -1, -1):
            item = self.chat_layout.itemAt(i)
            if item.widget():
                item.widget().deleteLater()
        self.current_bubble = None

    def _load_current_conversation(self):
        self._clear_messages()
        conv = self.history.get_current()
        self.title_label.setText(f"💬 {self.history.get_title()}")
        for msg in conv.get("messages", []):
            self._add_message_bubble(msg["role"], msg["content"])
        self._scroll_to_bottom()
        self.user_has_scrolled = False
        self._refresh_sidebar()

    def _add_message_bubble(self, role: str, content: str, reasoning: str = ""):
        bubble = MessageBubble(role, content, reasoning)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        return bubble

    # ============================================================
    #  滚动控制
    # ============================================================

    def _on_scroll(self, value):
        sb = self.scroll_area.verticalScrollBar()
        at_bottom = (value >= sb.maximum() - 20)
        self.user_has_scrolled = not at_bottom

    def _scroll_to_bottom(self):
        QTimer.singleShot(50, self._do_scroll)

    def _do_scroll(self):
        sb = self.scroll_area.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ============================================================
    #  输入控制
    # ============================================================

    def _on_input_changed(self):
        """监控输入长度"""
        length = len(self.input_edit.toPlainText())
        remaining = MAX_INPUT_LENGTH - length
        if remaining >= 0:
            self.char_count_label.setText(f"{length}/{MAX_INPUT_LENGTH}")
            self.char_count_label.setStyleSheet(
                f"color: {COLORS['text_muted']}; font-size: 11px; padding: 4px 4px 0 4px;"
            )
        else:
            self.char_count_label.setText(f"⚠ 超出 {abs(remaining)} 字符")
            self.char_count_label.setStyleSheet(
                "color: #D65A5A; font-size: 11px; padding: 4px 4px 0 4px; font-weight: 600;"
            )

    def eventFilter(self, obj, event):
        if obj == self.input_edit and event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key_Return and not (event.modifiers() & Qt.ShiftModifier):
                self._send_message()
                return True
        return super().eventFilter(obj, event)

    # ============================================================
    #  设置
    # ============================================================

    def _open_settings(self):
        dialog = SettingsDialog(
            self.client,
            self.config.server_url,
            self.config.model,
            self,
        )
        if dialog.exec() == QDialog.Accepted:
            url = dialog.get_url()
            model = dialog.get_model()
            if url:
                self.config.server_url = url
                self.client.update_url(url)
            self.config.model = model
            self._check_connection()

    # ============================================================
    #  消息发送与流式接收
    # ============================================================

    def _send_message(self):
        """发送消息"""
        try:
            if self.is_processing:
                return

            text = self.input_edit.toPlainText().strip()
            if not text:
                return

            # 长度校验
            if len(text) > MAX_INPUT_LENGTH:
                QMessageBox.warning(
                    self, "输入过长",
                    f"消息不能超过 {MAX_INPUT_LENGTH} 字符（当前 {len(text)} 字符）。"
                )
                return

            self._set_processing(True)

            # 显示用户消息
            self._add_message_bubble("user", text)
            self.history.add_message("user", text)
            self._refresh_sidebar()
            self.input_edit.clear()

            self.title_label.setText(f"💬 {self.history.get_title()}")

            # 创建空的 AI 回复气泡
            self.current_reasoning = ""
            self.current_bubble = self._add_message_bubble("assistant", "", "")
            self._scroll_to_bottom()

            # 准备消息历史
            conv = self.history.get_current()
            messages = conv.get("messages", [])
            chat_messages = [
                {"role": m["role"], "content": m["content"]}
                for m in messages
            ]
            _log.info("发送消息: %d 字, %d 条上下文", len(text), len(chat_messages))

            # 启动工作线程
            self.worker = StreamingWorker(self.client, chat_messages, self.config.model)
            self.worker.token_received.connect(self._on_token)
            self.worker.reasoning_received.connect(self._on_reasoning)
            self.worker.finished.connect(self._on_stream_finished)
            self.worker.error_occurred.connect(self._on_stream_error)
            self.worker.start()

        except Exception:
            _log.exception("_send_message 错误")
            try:
                self._add_message_bubble("assistant", f"⚠️ 发送失败: {traceback.format_exc()[-200:]}")
            except Exception:
                pass
            try:
                self._set_processing(False)
            except Exception:
                pass

    def _stop_generation(self):
        """停止当前生成"""
        if self.is_processing and hasattr(self, 'worker') and self.worker.isRunning():
            self.status_label.setText("⏹ 正在停止...")
            self.worker.cancel()

    def _set_processing(self, processing: bool):
        """切换处理状态 UI"""
        self.is_processing = processing
        self.send_btn.setEnabled(not processing)
        self.stop_btn.setVisible(processing)
        self.input_edit.setEnabled(not processing)
        if processing:
            self.input_edit.setPlaceholderText("AI 正在思考...")
        else:
            self.input_edit.setPlaceholderText("输入消息... (Enter 发送, Shift+Enter 换行)")
            self.input_edit.setFocus()

    def _on_token(self, token: str):
        try:
            if self.current_bubble:
                self.current_bubble.update_content(
                    self.current_bubble.content + token
                )
                if not self.user_has_scrolled:
                    self._scroll_to_bottom()
        except Exception:
            _log.exception("_on_token 错误")

    def _on_reasoning(self, text: str):
        try:
            self.current_reasoning += text
        except Exception:
            _log.exception("_on_reasoning 错误")

    def _on_stream_finished(self, full_content: str):
        try:
            if full_content:
                self.history.add_message("assistant", full_content)
                self._refresh_sidebar()
                if self.current_bubble and self.current_reasoning:
                    reasoning = self.current_reasoning
                    content = self.current_bubble.content
                    self.chat_layout.removeWidget(self.current_bubble)
                    self.current_bubble.deleteLater()
                    self.current_bubble = self._add_message_bubble("assistant", content, reasoning)
            elif self.current_bubble:
                self.current_bubble.update_content("⚠️ 模型返回了空内容，请重试")
                self.history.add_message("assistant", "⚠️ 模型返回了空内容，请重试")
        except Exception:
            _log.exception("_on_stream_finished 错误")
        self._set_processing(False)
        if not self.user_has_scrolled:
            self._scroll_to_bottom()

    def _on_stream_error(self, error: str):
        _log.warning("流式错误: %s", error)
        try:
            if self.current_bubble:
                self.current_bubble.update_content(f"⚠️ {error}")
        except Exception:
            _log.exception("_on_stream_error 错误")
        self._set_processing(False)
        self.status_label.setText(f"⚠️ {error}")

    # ============================================================
    #  窗口关闭
    # ============================================================

    def closeEvent(self, event):
        try:
            # 协作式取消，避免 terminate()
            if hasattr(self, 'worker') and self.worker.isRunning():
                self.worker.cancel()
                self.worker.wait(3000)
            # 停止心跳
            if self._heartbeat_timer is not None:
                self._heartbeat_timer.stop()
            # 保存窗口几何
            geo = self.saveGeometry().hex()
            self.config.window_geometry = geo
        except Exception:
            _log.exception("closeEvent 错误")
        event.accept()
