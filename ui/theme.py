"""淡蓝色配色主题"""

# 色彩方案
COLORS = {
    "app_bg": "#F0F5FF",
    "chat_bg": "#F5F9FF",
    "header_bg": "#E3EDFA",
    "header_text": "#1C2E4A",
    "user_bubble": "#C8DDF5",
    "user_text": "#1A2332",
    "assistant_bubble": "#FFFFFF",
    "assistant_text": "#1C2E4A",
    "reasoning_bg": "#EEF4FA",
    "reasoning_text": "#5A6B8A",
    "reasoning_header": "#4A7CB5",
    "input_bg": "#FFFFFF",
    "input_border": "#D0DCE8",
    "input_text": "#1C2E4A",
    "input_placeholder": "#9AABBF",
    "btn_primary": "#5B9BFF",
    "btn_primary_hover": "#4A8AE6",
    "btn_primary_text": "#FFFFFF",
    "btn_secondary": "#E3EDFA",
    "btn_secondary_hover": "#D6E4F5",
    "btn_secondary_text": "#3A5A80",
    "text_primary": "#1C2E4A",
    "text_secondary": "#6B7D9E",
    "text_muted": "#9AABBF",
    "border": "#D6E2F0",
    "border_light": "#E5EDF8",
    "shadow": "rgba(74, 144, 217, 0.08)",
    "scrollbar_bg": "#E8EFF8",
    "scrollbar_thumb": "#C0D0E5",
    "scrollbar_thumb_hover": "#A8B8D0",
}
def get_stylesheet():
    c = COLORS
    return f"""
    QWidget {{
        font-family: -apple-system, "Microsoft YaHei", "Segoe UI", sans-serif;
        font-size: 14px;
        color: {c["text_primary"]};
    }}
    QMainWindow {{
        background-color: {c["app_bg"]};
    }}
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    QScrollBar:vertical {{
        background-color: {c["scrollbar_bg"]};
        width: 8px;
        border-radius: 4px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background-color: {c["scrollbar_thumb"]};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: {c["scrollbar_thumb_hover"]};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QTextEdit {{
        background-color: {c["input_bg"]};
        border: 1px solid {c["input_border"]};
        border-radius: 12px;
        padding: 10px 16px;
        color: {c["input_text"]};
        font-size: 14px;
        selection-background-color: {c["btn_primary"]}40;
    }}
    QTextEdit:focus {{
        border-color: {c["btn_primary"]};
    }}
    QPushButton {{
        border: none;
        border-radius: 10px;
        padding: 8px 20px;
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton#btnSend {{
        background-color: {c["btn_primary"]};
        color: {c["btn_primary_text"]};
        padding: 10px 24px;
        border-radius: 12px;
    }}
    QPushButton#btnSend:hover {{
        background-color: {c["btn_primary_hover"]};
    }}
    QPushButton#btnSend:disabled {{
        background-color: {c["border"]};
        color: {c["text_muted"]};
    }}
    QPushButton#btnSettings {{
        background-color: transparent;
        color: {c["text_secondary"]};
        padding: 6px;
        border-radius: 8px;
        font-size: 20px;
    }}
    QPushButton#btnSettings:hover {{
        background-color: {c["btn_secondary"]};
        color: {c["text_primary"]};
    }}
    QPushButton#btnNewChat {{
        background-color: {c["btn_secondary"]};
        color: {c["btn_secondary_text"]};
        padding: 8px 16px;
        border-radius: 10px;
        font-size: 13px;
    }}
    QPushButton#btnNewChat:hover {{
        background-color: {c["btn_secondary_hover"]};
    }}
    QLabel {{
        color: {c["text_primary"]};
    }}
    QLabel#statusLabel {{
        color: {c["text_secondary"]};
        font-size: 13px;
    }}
    QLabel#headerTitle {{
        font-size: 16px;
        font-weight: 600;
        color: {c["header_text"]};
    }}
    QLineEdit {{
        background-color: {c["input_bg"]};
        border: 1px solid {c["input_border"]};
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 14px;
        color: {c["input_text"]};
        selection-background-color: {c["btn_primary"]}40;
    }}
    QLineEdit:focus {{
        border-color: {c["btn_primary"]};
    }}
    QDialog {{
        background-color: {c["app_bg"]};
    }}
    """

def _get_pygments_css():
    """生成 Pygments 语法高亮 CSS（适配淡蓝色主题）"""
    try:
        from pygments.formatters import HtmlFormatter
        return HtmlFormatter(style="default", noclasses=False).get_style_defs(".codehilite")
    except Exception:
        return ""


def get_markdown_style():
    c = COLORS
    pygments_css = _get_pygments_css()
    return f"""
    <style>
        body {{
            font-family: -apple-system, "Microsoft YaHei", "Segoe UI", sans-serif;
            font-size: 14px;
            line-height: 1.7;
            color: {c["assistant_text"]};
            margin: 0;
            padding: 0;
        }}
        p {{ margin: 6px 0; }}
        p:first-child {{ margin-top: 0; }}
        p:last-child {{ margin-bottom: 0; }}
        code {{
            background-color: #EEF2F8;
            padding: 2px 6px;
            border-radius: 4px;
            font-family: "Cascadia Code", "Fira Code", Consolas, monospace;
            font-size: 13px;
            color: #2D4A7A;
        }}
        pre {{
            background-color: #F4F7FB;
            border: 1px solid {c["border_light"]};
            border-radius: 8px;
            padding: 12px 16px;
            overflow-x: auto;
            margin: 8px 0;
        }}
        pre code {{
            background: none;
            padding: 0;
            border-radius: 0;
            font-size: 13px;
            color: {c["assistant_text"]};
            line-height: 1.5;
        }}
        h1, h2, h3, h4 {{
            color: {c["header_text"]};
            margin: 12px 0 6px 0;
        }}
        h1 {{ font-size: 20px; }}
        h2 {{ font-size: 18px; }}
        h3 {{ font-size: 16px; }}
        ul, ol {{ margin: 6px 0; padding-left: 24px; }}
        li {{ margin: 3px 0; }}
        blockquote {{
            border-left: 3px solid {c["btn_primary"]}80;
            margin: 8px 0;
            padding: 4px 12px;
            color: {c["text_secondary"]};
            background-color: {c["reasoning_bg"]};
            border-radius: 4px;
        }}
        table {{
            border-collapse: collapse;
            margin: 8px 0;
            width: 100%;
        }}
        th, td {{
            border: 1px solid {c["border"]};
            padding: 6px 12px;
            text-align: left;
        }}
        th {{
            background-color: {c["reasoning_bg"]};
            font-weight: 600;
        }}
        a {{
            color: {c["btn_primary"]};
            text-decoration: none;
        }}
        a:hover {{
            text-decoration: underline;
        }}
    {pygments_css}
    </style>
    """

def get_user_message_html(content):
    import html
    escaped = html.escape(content)
    return f'<div style="font-size: 14px; line-height: 1.6; color: {COLORS["user_text"]};">{escaped.replace(chr(10), "<br>")}</div>'

def get_assistant_message_html(content):
    import html
    try:
        import markdown as md_lib
        html_content = md_lib.markdown(
            content,
            extensions=["fenced_code", "codehilite", "tables", "nl2br"]
        )
    except ImportError:
        # 降级：纯文本 + 换行
        html_content = html.escape(content).replace("\n", "<br>")
    except Exception:
        html_content = html.escape(content).replace("\n", "<br>")
    style = get_markdown_style()
    return f"{style}\n<body>\n{html_content}\n</body>"
