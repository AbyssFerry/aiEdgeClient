"""FastAPI 聊天客户端"""

import asyncio
import json

import httpx

from core.config import get_api_config

API_BASE_URL = get_api_config().base_url


async def chat_non_stream(message: str, thread_id: str = "terminal_thread"):
    """非流式聊天"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/chat",
            json={"message": message, "thread_id": thread_id},
            timeout=60.0
        )
        response.raise_for_status()
        result = response.json()
        # 适配 ApiResponse[ChatResponse] 格式
        if result.get("code") == 200 and result.get("data"):
            return result["data"]["response"]
        raise ValueError(f"请求失败: {result.get('message', '未知错误')}")


async def get_summary(thread_id: str = "terminal_thread"):
    """获取对话摘要"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/summary",
            json={"thread_id": thread_id},
            timeout=10.0
        )
        response.raise_for_status()
        result = response.json()
        # 适配 ApiResponse[SummaryResponse] 格式
        if result.get("code") == 200 and result.get("data"):
            return result["data"]
        raise ValueError(f"请求失败: {result.get('message', '未知错误')}")


async def list_threads():
    """获取线程列表"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/threads",
            timeout=10.0,
        )
        response.raise_for_status()
        result = response.json()
        # 适配 ApiResponse[ThreadListResponse] 格式
        if result.get("code") == 200 and result.get("data"):
            return result["data"]
        raise ValueError(f"请求失败: {result.get('message', '未知错误')}")


async def get_history(thread_id: str):
    """获取指定线程的历史记录"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/threads/{thread_id}/messages",
            timeout=15.0,
        )
        response.raise_for_status()
        result = response.json()
        # 适配 ApiResponse[ConversationHistoryResponse] 格式
        if result.get("code") == 200 and result.get("data"):
            return result["data"]
        raise ValueError(f"请求失败: {result.get('message', '未知错误')}")


async def health_check():
    """健康检查"""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/health",
            timeout=5.0,
        )
        response.raise_for_status()
        return response.json()


async def initialize_llm(
    model: str,
    base_url: str,
    api_key: str,
    temperature: float | None = None,
):
    """调用 /llm/init 注入或更新 LLM 配置"""
    payload = {
        "model": model,
        "base_url": base_url,
        "api_key": api_key,
    }
    if temperature is not None:
        payload["temperature"] = temperature
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/llm/init",
            json=payload,
            timeout=15.0,
        )
        response.raise_for_status()
        result = response.json()
        if result.get("code") == 200 and result.get("data"):
            return result["data"]
        raise ValueError(f"初始化模型失败: {result.get('message', '未知错误')}")


async def chat_stream(message: str, thread_id: str = "terminal_thread"):
    """
    基于 SSE 的流式聊天客户端
    
    解析 SSE 事件类型：
    - start: 连接建立事件
    - message: 消息内容事件
    - ping: 心跳事件
    - error: 错误事件
    - end: 对话结束事件
    """
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            f"{API_BASE_URL}/chat/stream",
            json={"message": message, "thread_id": thread_id},
            timeout=60.0,
            headers={"Accept": "text/event-stream"},
        ) as response:
            response.raise_for_status()

            buffer = ""

            async for chunk in response.aiter_text():
                if not chunk:
                    continue
                buffer += chunk

                # 事件以双换行符分隔
                parts = buffer.split("\n\n")
                buffer = parts[-1]  # 保留未完成的部分

                for raw_event in parts[:-1]:
                    if not raw_event.strip():
                        continue
                        
                    event_type = "message"  # 默认事件类型
                    data_lines: list[str] = []
                    
                    for line in raw_event.splitlines():
                        if line.startswith(":"):
                            # 注释行，忽略
                            continue
                        if line.startswith("event:"):
                            event_type = line.split(":", 1)[1].strip()
                        elif line.startswith("data:"):
                            data_lines.append(line.split(":", 1)[1].lstrip())
                        # 其他字段（id/retry）忽略

                    # 解析 JSON 数据
                    data_text = "\n".join(data_lines) if data_lines else "{}"
                    try:
                        payload = json.loads(data_text) if data_text else {}
                    except json.JSONDecodeError:
                        payload = {"raw": data_text}

                    # 根据事件类型处理
                    if event_type == "start":
                        # 连接建立，静默处理
                        pass
                    elif event_type == "ping":
                        # 心跳事件，静默处理
                        pass
                    elif event_type == "message":
                        content = payload.get("content", "")
                        if content:
                            print(content, end="", flush=True)
                    elif event_type == "error":
                        code = payload.get("code", "?")
                        msg = payload.get("message", "未知错误")
                        print(f"\n错误[{code}]: {msg}")
                        return
                    elif event_type == "end":
                        # 对话结束
                        print()
                        return


async def main():
    """运行命令行聊天客户端"""
    if not API_BASE_URL:
        raise RuntimeError("未配置 API_BASE_URL，请在 core/config.py 中设置 APIConfig.base_url。")

    # 健康检查
    try:
        await health_check()
        print("✓ 服务器连接成功")
    except Exception as e:
        print(f"✗ 服务器连接失败: {e}")
        print(f"请确保服务器已在 {API_BASE_URL} 上运行")
        return

    print("\n=== LLM 聊天客户端 ===")
    print("使用流式模式进行对话")
    print("\n可用命令：")
    print("  /summary         - 查看当前对话摘要")
    print("  /threads         - 列出所有会话")
    print("  /thread <id>     - 切换到指定会话")
    print("  /history         - 查看当前会话历史")
    print("  /current         - 显示当前会话ID")
    print("  /init <model> <base_url> <api_key> [temperature]  - 注入或更新 LLM 配置")
    print("  /help            - 显示帮助信息")
    print("  <空行> 或 /quit  - 退出客户端")
    print()

    thread_id = "terminal_thread"
    print(f"当前会话: {thread_id}\n")

    while True:
        user_text = await asyncio.to_thread(input, f"[{thread_id}] 你: ")

        if not user_text.strip():
            print("会话结束。")
            break

        normalized = user_text.strip()
        
        # 处理退出命令
        if normalized.lower() in ["/quit", "/exit"]:
            print("会话结束。")
            break
        
        # 处理帮助命令
        if normalized.lower() in ["/help", "/h", "?"]:
            print("\n可用命令：")
            print("  /summary         - 查看当前对话摘要")
            print("  /threads         - 列出所有会话")
            print("  /thread <id>     - 切换到指定会话")
            print("  /history         - 查看当前会话历史")
            print("  /current         - 显示当前会话ID")
            print("  /init <model> <base_url> <api_key> [temperature]  - 注入或更新 LLM 配置")
            print("  /help            - 显示帮助信息")
            print("  /quit            - 退出客户端")
            print()
            continue
        
        parts = normalized.split()
        command = parts[0]
        
        # 显示当前会话
        if command == "/current":
            print(f"\n当前会话: {thread_id}\n")
            continue

        if command == "/init":
            if len(parts) < 4:
                print("\n用法：/init <model> <base_url> <api_key> [temperature]\n")
                continue
            model_name = parts[1]
            base_url = parts[2]
            api_key = parts[3]
            temperature_value: float | None = None
            if len(parts) >= 5:
                temp_text = parts[4]
                try:
                    temperature_value = float(temp_text)
                except ValueError:
                    print("\n温度参数必须是数字，例如 0.8\n")
                    continue
            try:
                data = await initialize_llm(
                    model_name, base_url, api_key, temperature_value
                )
                model_name = data.get("model_name", "unknown")
                status = "已更新" if data.get("reinitialized") else "已初始化"
                print(f"\nLLM {status}: {model_name}\n")
            except (httpx.HTTPError, ValueError) as exc:
                print(f"\n初始化失败: {exc}\n")
            continue

        # 处理摘要命令
        if command == "/summary":
            try:
                result = await get_summary(thread_id)
                summary = result.get("summary", "")
                has_summary = result.get("has_summary", False)
                
                if has_summary:
                    print(f"\n当前对话摘要:\n{summary}\n")
                else:
                    print(f"\n{summary}\n")
            except (httpx.HTTPError, ValueError) as e:
                print(f"\n获取摘要失败: {e}\n")
            continue

        if command == "/thread":
            if len(parts) < 2:
                print("\n用法：/thread <新线程ID>\n")
                continue
            thread_id = parts[1]
            print(f"\n已切换至线程: {thread_id}\n")
            continue

        if command == "/threads":
            try:
                data = await list_threads()
                threads = data.get("threads", [])
                if not threads:
                    print("\n暂无会话记录。\n")
                else:
                    print("\n会话列表：")
                    for idx, item in enumerate(threads, 1):
                        last_id = item.get("last_checkpoint_id") or "-"
                        marker = "*" if item.get("thread_id") == thread_id else " "
                        print(f" {marker} {idx}. {item.get('thread_id')} (last checkpoint: {last_id})")
                    print()
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    print("\n未找到会话记录。\n")
                else:
                    print(f"\n获取会话列表失败: {exc}\n")
            except (httpx.HTTPError, ValueError) as exc:
                print(f"\n获取会话列表失败: {exc}\n")
            continue

        if command == "/history":
            try:
                result = await get_history(thread_id)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    print("\n当前线程暂无历史记录。\n")
                else:
                    print(f"\n获取历史失败: {exc}\n")
                continue
            except (httpx.HTTPError, ValueError) as exc:
                print(f"\n获取历史失败: {exc}\n")
                continue

            messages = result.get("messages", [])
            if not messages:
                print("\n暂无消息记录。\n")
            else:
                print("\n历史消息：")
                for msg in messages:
                    role = msg.get("role", "unknown")
                    content = msg.get("content", "") or "(空)"
                    print(f"[{role}] {content}")
                print()
            continue

        try:
            print("AI: ", end="", flush=True)
            await chat_stream(user_text, thread_id)
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code == 500:
                print(f"\n服务器错误: 模型可能未正确初始化")
            elif status_code == 404:
                print(f"\n错误: 端点不存在")
            else:
                print(f"\nHTTP错误 [{status_code}]: {exc}")
        except httpx.HTTPError as e:
            print(f"\n网络错误: {e}")
        except ValueError as e:
            print(f"\n数据错误: {e}")
        except KeyboardInterrupt:
            print("\n会话中断。")
            break
        except Exception as e:
            print(f"\n未知错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())