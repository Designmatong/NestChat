import json
import threading
from typing import Callable, Optional

import httpx

from .logger import get_logger

_log = get_logger(__name__)


class OllamaClient:
    """连接 Ollama API，支持流式输出和取消"""

    def __init__(self, server_url: str = "http://192.168.1.100:11434"):
        self.server_url = server_url.rstrip("/")
        self._cancel_event = threading.Event()
        self._stream_client: Optional[httpx.Client] = None
        self._request_lock = threading.Lock()  # 防止并发请求导致服务器 502

    def update_url(self, url: str):
        self.server_url = url.rstrip("/")

    def cancel_stream(self):
        """取消当前正在进行的流式请求（线程安全）"""
        self._cancel_event.set()
        # 关闭底层连接可以立即中断 iter_lines 阻塞
        if self._stream_client is not None:
            try:
                self._stream_client.close()
            except Exception:
                pass

    def check_connection(self) -> tuple:
        """检查是否能连接到服务器，返回 (是否成功, 消息, 模型列表)"""
        if not self._request_lock.acquire(timeout=0.5):
            return False, "服务器正忙，请稍后重试", []
        try:
            resp = httpx.get(f"{self.server_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                models = data.get("models", [])
                if models:
                    names = [m.get("name", "?") for m in models]
                    return True, f"已连接 · 可用模型: {', '.join(names)}", models
                else:
                    return True, "已连接（无可用模型）", []
            else:
                return False, f"服务器返回状态码 {resp.status_code}", []
        except httpx.ConnectError:
            return False, "无法连接，请检查地址是否正确", []
        except httpx.TimeoutException:
            return False, "连接超时", []
        except Exception as e:
            return False, f"连接失败: {str(e)}", []
        finally:
            self._request_lock.release()

    def get_models(self) -> list:
        """获取服务器上的模型列表"""
        try:
            resp = httpx.get(f"{self.server_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                return resp.json().get("models", [])
        except Exception:
            pass
        return []

    def chat_stream(
        self,
        messages: list,
        model: str = "",
        on_token: Callable[[str], None] = None,
        on_reasoning: Callable[[str], None] = None,
        on_done: Callable[[str], None] = None,
        on_error: Callable[[str], None] = None,
    ):
        """
        流式对话。支持通过 cancel_stream() 取消。

        Args:
            messages: 消息列表 [{"role": "...", "content": "..."}]
            model: 模型名称，空字符串使用默认
            on_token: 每个 token 回调
            on_reasoning: 推理内容回调（DeepSeek 等模型）
            on_done: 完成回调，参数为完整内容
            on_error: 错误回调
        """
        # 获取请求锁，防止与 check_connection 等并发冲突
        self._request_lock.acquire()

        # 重置取消标志
        self._cancel_event.clear()

        ollama_messages = []
        for m in messages:
            ollama_messages.append({
                "role": m["role"],
                "content": m["content"]
            })

        payload = {
            "messages": ollama_messages,
            "stream": True,
        }
        if model:
            payload["model"] = model

        full_content = ""
        reasoning_content = ""
        reasoning_tag_open = False

        try:
            self._stream_client = httpx.Client(timeout=httpx.Timeout(300, connect=10))
            try:
                with self._stream_client.stream(
                    "POST", f"{self.server_url}/api/chat", json=payload
                ) as resp:
                    if resp.status_code != 200:
                        # 流式响应中不能直接访问 .text，需要先 read()
                        try:
                            error_body = resp.read()[:500].decode("utf-8", errors="replace")
                        except Exception:
                            error_body = "(无法读取响应内容)"
                        if on_error:
                            on_error(f"API 错误 ({resp.status_code}): {error_body}")
                        return

                    for line in resp.iter_lines():
                        # 检查是否被取消
                        if self._cancel_event.is_set():
                            if on_error:
                                on_error("已停止生成")
                            return

                        if not line.strip():
                            continue

                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue

                        # ── 提取 delta 内容（兼容多种 API 格式）──
                        # 格式 1: 标准 Ollama → {"message": {"content": "..."}}
                        # 格式 2: 简化 Ollama → {"content": "..."}
                        # 格式 3: OpenAI 兼容 → {"choices": [{"delta": {"content": "..."}}]}
                        delta = (
                            data.get("message", {}).get("content", "")
                            or data.get("content", "")
                        )
                        if not delta and "choices" in data:
                            try:
                                delta = data["choices"][0].get("delta", {}).get("content", "")
                            except (IndexError, KeyError, TypeError):
                                delta = ""

                        # 提取 reasoning_content（兼容多种格式）
                        reasoning_delta = (
                            data.get("message", {}).get("reasoning_content", "")
                            or data.get("reasoning_content", "")
                        )
                        if not reasoning_delta and "choices" in data:
                            try:
                                reasoning_delta = (
                                    data["choices"][0]
                                    .get("delta", {})
                                    .get("reasoning_content", "")
                                )
                            except (IndexError, KeyError, TypeError):
                                pass
                        if reasoning_delta:
                            reasoning_content += reasoning_delta
                            if on_reasoning:
                                on_reasoning(reasoning_delta)

                        if not delta:
                            # 检查 done 标志（可在此结束流）
                            if data.get("done"):
                                if on_done:
                                    on_done(full_content)
                                return
                            continue

                        # --- <think> 标签解析 ---
                        if "<think>" in delta and not reasoning_tag_open:
                            reasoning_tag_open = True
                            parts = delta.split("<think>", 1)
                            if parts[0]:
                                full_content += parts[0]
                                if on_token:
                                    on_token(parts[0])
                            # 处理 <think> 之后的内容（如果同在一个 delta 中）
                            if len(parts) > 1 and parts[1]:
                                rest = parts[1]
                                if "</think>" in rest:
                                    think_part, after_think = rest.split("</think>", 1)
                                    reasoning_content += think_part
                                    if on_reasoning:
                                        on_reasoning(think_part)
                                    reasoning_tag_open = False
                                    if after_think:
                                        full_content += after_think
                                        if on_token:
                                            on_token(after_think)
                                else:
                                    reasoning_content += rest
                                    if on_reasoning:
                                        on_reasoning(rest)
                            continue

                        if reasoning_tag_open:
                            if "</think>" in delta:
                                think_part, after_think = delta.split("</think>", 1)
                                reasoning_content += think_part
                                if on_reasoning:
                                    on_reasoning(think_part)
                                reasoning_tag_open = False
                                if after_think:
                                    full_content += after_think
                                    if on_token:
                                        on_token(after_think)
                            else:
                                reasoning_content += delta
                                if on_reasoning:
                                    on_reasoning(delta)
                        else:
                            full_content += delta
                            if on_token:
                                on_token(delta)

                        if data.get("done"):
                            if on_done:
                                on_done(full_content)
                            return

            finally:
                self._stream_client = None

            # 流自然结束（没有 done 标志的情况）
            if on_done:
                on_done(full_content)

        except httpx.ConnectError:
            if on_error:
                on_error("无法连接到服务器，请检查地址")
        except httpx.TimeoutException:
            if on_error:
                on_error("请求超时，请重试")
        except httpx.StreamClosed:
            if self._cancel_event.is_set():
                # 用户主动取消，不报错
                if on_done:
                    on_done(full_content)
            elif on_error:
                on_error("连接意外断开，请重试")
        except OSError:
            if self._cancel_event.is_set():
                if on_done:
                    on_done(full_content)
            elif on_error:
                on_error("网络连接中断，请重试")
        except Exception as e:
            _log.exception("chat_stream 未预期的错误")
            if on_error:
                on_error(f"发生错误: {str(e)}")
        finally:
            self._stream_client = None
            self._cancel_event.clear()
            self._request_lock.release()
