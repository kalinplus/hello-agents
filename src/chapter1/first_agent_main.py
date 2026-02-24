import re
from src.chapter1.agent_system_prompt import AGENT_SYSTEM_PROMPT
from src.chapter1.tools import available_tools
from src.chapter1.llm_client import OpenAICompatibleClient
import os
from dotenv import load_dotenv

def main():
    # --- 1. 配置 LLM 客户端 ---
    # 加载 .env 文件中的环境变量
    load_dotenv("/home/hkl/hello-agents/.env")

    # 从环境变量中读取配置
    API_KEY = os.getenv("API_KEY")
    BASE_URL = os.getenv("BASE_URL")
    MODEL_ID = os.getenv("MODEL_ID")
    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
    os.environ['TAVILY_API_KEY'] = TAVILY_API_KEY

    llm = OpenAICompatibleClient(model=MODEL_ID, api_key=API_KEY, base_url=BASE_URL)


    # --- 2. 初始化 ---
    user_prompt = "帮我查询今天上海的天气，然后根据天气推荐合适的旅游景点"
    prompt_history = [f"用户请求: {user_prompt}"]
    print(f"用户输入: {user_prompt}\n" + "="*40)


    # --- 3. 运行主循环 ---
    for i in range(5): # 设置最大循环次数
        print(f"--- 循环 {i+1} ---\n")

        # 3.1 构建 prompt 
        # 将列表转换为字符串，因为 API content 必须是字符串
        prompt = '\n'.join(prompt_history)
    
        # 3.2. 调用LLM进行思考
        llm_output = llm.generate(prompt, AGENT_SYSTEM_PROMPT)
        # 模型可能会输出多余的Thought-Action，需要截断
        match = re.search(
            pattern=r"(Thought:.*?Action:.*?)(?=\n\s*(?:Thought:|Action:|Observation:)|\Z)",
            string=llm_output,
            flags=re.DOTALL
        )
        if match: 
            truncated = match.group(1).strip()
            if llm_output.strip() != truncated:
                llm_output = truncated
                print("[INFO] 已截断多余的 Thought-Action 对") 
        print(f"模型输出:\n{llm_output}\n")
        prompt_history.append(llm_output)
    
        # 3.3 解析并执行行动 (一共就两个行动) (使用正则表达式解析并用代码执行)
        action_match = re.search(
            pattern=r"Action:(.*)",
            string=llm_output,
            flags=re.DOTALL
        )  # [NOTE] 之前没有加flags，实际上因为不知道Action之后会不会换行，是需要的
        # 3.3.1 处理 action 没有匹配上预定义的两个行动的情况
        if not action_match:
            print(f"[ERROR]未定义的行动 - {action_match}")
            prompt_history.pop() 
            continue 
    
        # [NOTE] 这里使用了 action_match.group(1)，要求是不包含 Action，所以上面的 action_match 的匹配
        # 应该是 r"Action:(.*)" 而不是 r"(Action:.*)"（括号创建捕获组）
        action_str = action_match.group(1).strip()
        # print(f"[DEBUG] action str: {action_str}")
        # 3.3.2 处理 action 是 Finish[最终答案] 的情况
        if action_str.startswith("Finish"):
            final_answer = re.search(
                pattern=r"(?:Finish\[)(.*?)(?=(?:\]))",
                string=action_str,
                flags=re.DOTALL
            ).group(1)
            print(f"[INFO] 最终回答：{final_answer}")
            break
        # 3.3.3 处理 action 是要工具调用的情况
        # 解析要调用的工具名及其参数
        tool_name = re.search(
            pattern=r"(\w+)\(",
            string=action_str
        ).group(1)
        args_str = re.search(
            pattern=r"\((.*)\)",
            string=action_str
        ).group(1)
        kwargs = dict(
            re.findall(
                # str 肯定是 \w+，它是 key，用一个捕获分组捕获
                # [^"] 代表匹配任意不是双引号的字符，这里我们不会传入变量，肯定是字符串
                # * 就匹配任意后续直到
                pattern=r'(\w+)\s*=\s*"([^"]*)"',  # [NOTE] 看不太懂，让AI解释下; [DONE] 能看懂了
                string=args_str
            )
        )
        print(f"[DEBUG] tool name: {tool_name}")
        print(f"[DEBUG] args str: {args_str}")
        print(f"[DEBUG] kwargs: {kwargs}")

        # 使用工具，得到观察
        if tool_name in available_tools:
            # [NOTE] 修复: 使用 **kwargs 解包字典，而不是 *kwargs
            # 前者传入 key-value pair；后者只传入 key 作为位置参数
            observation = available_tools[tool_name](**kwargs)  
        else: 
            print(f"[ERROR] 未定义的工具调用 - {tool_name}")
            continue
        # 3.4 记录观察结果
        observation_str = f"Observation: {observation}"
        print(f"{observation_str}\n" + "="*40)
        prompt_history.append(observation_str)
    
if __name__ == "__main__":
    main()