import json
import os
from pathlib import Path


class Config:
    """管理软件配置（服务器地址、模型等）"""
    
    CONFIG_FILE = Path.home() / ".nestchat" / "config.json"
    
    def __init__(self):
        self.data = self._load_defaults()
        self._load()
    
    def _load_defaults(self) -> dict:
        return {
            "server_url": "http://192.168.1.100:11434",
            "model": "",  # 空=使用默认模型
            "window_geometry": None,
        }
    
    def _load(self):
        self.CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if self.CONFIG_FILE.exists():
            try:
                loaded = json.loads(self.CONFIG_FILE.read_text(encoding="utf-8"))
                self.data.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass
    
    def save(self):
        self.CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        self.CONFIG_FILE.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    
    @property
    def server_url(self) -> str:
        return self.data.get("server_url", "http://192.168.1.100:11434")
    
    @server_url.setter
    def server_url(self, url: str):
        self.data["server_url"] = url.rstrip("/")
        self.save()
    
    @property
    def model(self) -> str:
        return self.data.get("model", "")
    
    @model.setter
    def model(self, name: str):
        self.data["model"] = name
        self.save()
    
    @property
    def window_geometry(self):
        return self.data.get("window_geometry")
    
    @window_geometry.setter
    def window_geometry(self, geo):
        self.data["window_geometry"] = geo
        self.save()
