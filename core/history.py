import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class ChatHistory:
    """管理对话历史（本地 JSON 存储）"""
    
    HISTORY_DIR = Path.home() / ".nestchat"
    
    def __init__(self):
        self.HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        self.current_id: Optional[str] = None
        self.conversations: Dict[str, dict] = {}
        self._load_all()
    
    def _list_files(self) -> list:
        return sorted(
            self.HISTORY_DIR.glob("chat_*.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True
        )
    
    def _load_all(self):
        for f in self._list_files():
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                self.conversations[data["id"]] = data
            except (json.JSONDecodeError, IOError):
                pass
    
    def _save_conversation(self, conv: dict):
        path = self.HISTORY_DIR / f"chat_{conv['id']}.json"
        path.write_text(json.dumps(conv, ensure_ascii=False, indent=2), encoding="utf-8")
    
    def new_conversation(self) -> str:
        """创建新会话，返回会话 ID"""
        import uuid
        conv_id = str(uuid.uuid4())[:8]
        conv = {
            "id": conv_id,
            "title": f"对话 {datetime.now().strftime('%m-%d %H:%M')}",
            "created_at": datetime.now().isoformat(),
            "messages": []
        }
        self.conversations[conv_id] = conv
        self.current_id = conv_id
        self._save_conversation(conv)
        return conv_id
    
    def get_current(self) -> dict:
        if self.current_id is None or self.current_id not in self.conversations:
            self.new_conversation()
        return self.conversations[self.current_id]
    
    def add_message(self, role: str, content: str):
        conv = self.get_current()
        conv["messages"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        self._save_conversation(conv)
    
    def update_last_message(self, content: str):
        """更新最后一条消息的内容（用于流式输出）"""
        conv = self.get_current()
        if conv["messages"]:
            conv["messages"][-1]["content"] = content
            self._save_conversation(conv)
    
    def get_conversations(self) -> List[dict]:
        return sorted(
            self.conversations.values(),
            key=lambda c: c.get("created_at", ""),
            reverse=True
        )
    
    def switch_to(self, conv_id: str):
        if conv_id in self.conversations:
            self.current_id = conv_id
    
    def delete_conversation(self, conv_id: str):
        if conv_id in self.conversations:
            del self.conversations[conv_id]
            path = self.HISTORY_DIR / f"chat_{conv_id}.json"
            if path.exists():
                path.unlink()
            if self.current_id == conv_id:
                self.current_id = None
    
    def get_title(self) -> str:
        conv = self.get_current()
        msgs = conv.get("messages", [])
        if msgs and msgs[0]["role"] == "user":
            text = msgs[0]["content"][:30]
            return text + ("..." if len(msgs[0]["content"]) > 30 else "")
        return conv.get("title", "新对话")
