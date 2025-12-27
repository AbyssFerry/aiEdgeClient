from langchain_openai import ChatOpenAI
from pydantic import SecretStr
from config import config
from tools import get_current_time

def main():
    # 配置本地部署的模型，绑定工具
    llm = ChatOpenAI(
        model=config.model_name,
        base_url=config.base_url,
        api_key=SecretStr(config.api_key),
        temperature=config.temperature,
    ).bind_tools([get_current_time])
    
    print("AI 对话助手已启动（输入 'exit' 或 'quit' 退出）")
    print()
    
    while True:
        try:
            # 获取用户输入
            user_input = input("你: ").strip()
            
            if user_input.lower() in ['exit', 'quit', '退出']:
                print("再见！")
                break
            
            if not user_input:
                continue
            
            # 流式输出
            print("AI: ", end="", flush=True)
            for chunk in llm.stream(user_input):
                print(chunk.content, end="", flush=True)
            print()  # 换行
            print()
            
        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"错误: {e}")
            print()


if __name__ == "__main__":
    main()
