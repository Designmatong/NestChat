from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QSizePolicy, QFrame
)
from PySide6.QtCore import Qt


from .theme import (
    COLORS, get_user_message_html, get_assistant_message_html
)


class MessageBubble(QFrame):
    """单个消息气泡"""

    def __init__(self, role: str, content: str = "", reasoning: str = "", parent=None):
        super().__init__(parent)
        self.role = role
        self._content = content
        self._reasoning = reasoning
        self._reasoning_visible = False
        self._is_user = role == "user"
        self.setup_ui()
        self.set_content(content, reasoning)

    def setup_ui(self):
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("background: transparent;")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(16, 4, 16, 4)

        self.bubble_widget = QWidget()
        self.bubble_widget.setMinimumWidth(200)
        self.bubble_widget.setMaximumWidth(680)

        bubble_layout = QVBoxLayout(self.bubble_widget)
        bubble_layout.setContentsMargins(0, 0, 0, 0)
        bubble_layout.setSpacing(0)

        # 推理过程（可折叠）
        self.reasoning_container = QWidget()
        self.reasoning_container.setVisible(False)
        rl = QVBoxLayout(self.reasoning_container)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(4)

        # 推理头部按钮
        self.reasoning_toggle = QPushButton("  💭  查看推理过程  ▶")
        self.reasoning_toggle.setCursor(Qt.PointingHandCursor)
        self.reasoning_toggle.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                color: {COLORS["reasoning_header"]};
                font-size: 12px;
                font-weight: 500;
                padding: 4px 0;
                text-align: left;
            }}
            QPushButton:hover {{
                color: {COLORS["btn_primary"]};
            }}
        """)
        self.reasoning_toggle.clicked.connect(self._toggle_reasoning)
        rl.addWidget(self.reasoning_toggle)

        # 推理内容区域
        self.reasoning_content = QTextEdit()
        self.reasoning_content.setReadOnly(True)
        self.reasoning_content.setMaximumHeight(200)
        self.reasoning_content.setFrameShape(QFrame.NoFrame)
        self.reasoning_content.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.reasoning_content.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS["reasoning_bg"]};
                border: 1px solid {COLORS["border_light"]};
                border-radius: 8px;
                padding: 8px 12px;
                color: {COLORS["reasoning_text"]};
                font-size: 12px;
                font-family: "Microsoft YaHei", sans-serif;
            }}
        """)
        rl.addWidget(self.reasoning_content)

        bubble_layout.addWidget(self.reasoning_container)

        # 消息内容
        self.content_display = QTextEdit()
        self.content_display.setReadOnly(True)
        self.content_display.setFrameShape(QFrame.NoFrame)
        self.content_display.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.content_display.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.content_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.content_display.document().setDocumentMargin(6)
        self.content_display.setTextInteractionFlags(
            Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse
        )
        self.content_display.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                border: none;
                padding: 0;
            }}
        """)
        bubble_layout.addWidget(self.content_display)

        # 对齐
        if self._is_user:
            outer.addStretch()
            outer.addWidget(self.bubble_widget)
            self.bubble_widget.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS["user_bubble"]};
                    border-radius: 16px;
                    border-bottom-right-radius: 6px;
                    padding: 4px 0;
                }}
            """)
        else:
            outer.addWidget(self.bubble_widget)
            outer.addStretch()
            self.bubble_widget.setStyleSheet(f"""
                QWidget {{
                    background-color: {COLORS["assistant_bubble"]};
                    border: 1px solid {COLORS["border_light"]};
                    border-radius: 16px;
                    border-bottom-left-radius: 6px;
                    padding: 4px 0;
                }}
            """)

    def set_content(self, content: str, reasoning: str = ""):
        self._content = content
        self._reasoning = reasoning

        if reasoning:
            self.reasoning_container.setVisible(True)
            self.reasoning_content.setPlainText(reasoning)
            self.reasoning_toggle.setText("  💭  查看推理过程  ▶")
            self._reasoning_visible = False
            self.reasoning_content.setVisible(False)
        else:
            self.reasoning_container.setVisible(False)

        if self._is_user:
            html = get_user_message_html(content)
        else:
            html = get_assistant_message_html(content)

        self.content_display.setHtml(html)

        # 自动调整高度（延迟到布局完成后计算）
        self._adjust_height()

    def _adjust_height(self):
        """根据文档内容自动调整气泡高度"""
        from PySide6.QtCore import QTimer
        viewport_width = self.content_display.viewport().width()
        if viewport_width > 0:
            self._apply_height(viewport_width)
        else:
            # 布局尚未完成，延迟计算
            QTimer.singleShot(10, self._adjust_height)

    def _apply_height(self, width):
        self.content_display.document().setTextWidth(width)
        doc_height = int(self.content_display.document().size().height()) + 4
        self.content_display.setFixedHeight(doc_height)

    def _toggle_reasoning(self):
        self._reasoning_visible = not self._reasoning_visible
        self.reasoning_content.setVisible(self._reasoning_visible)
        if self._reasoning_visible:
            self.reasoning_toggle.setText("  💭  推理过程  ▼")
        else:
            self.reasoning_toggle.setText("  💭  查看推理过程  ▶")

    def update_content(self, content: str):
        """流式更新消息内容"""
        self._content = content
        html = get_assistant_message_html(content)
        self.content_display.setHtml(html)
        self._adjust_height()

    @property
    def content(self) -> str:
        """只读访问当前消息内容"""
        return self._content

