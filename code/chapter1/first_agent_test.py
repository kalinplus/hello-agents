import re
from code.chapter1.agent_system_prompt import AGENT_SYSTEM_PROMPT
from code.chapter1.tools import available_tools
from code.chapter1.llm_client import OpenAICompatibleClient
import os
from dotenv import load_dotenv

# --- 1. 配置 LLM 客户端 ---
# 加载 .env 文件中的环境变量
load_dotenv("/home/hkl/hello-agents/.env")

# 从环境变量中读取配置
API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL")
MODEL_ID = os.getenv("MODEL_ID")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

llm = OpenAICompatibleClient(model=MODEL_ID, api_key=API_KEY, base_url=BASE_URL)



# --- 2. 初始化 ---
user_prompt = "帮我查询今天上海的天气，然后根据天气推荐合适的旅游景点"
prompt_history = [f"用户请求: {user_prompt}"]

print(f"用户输入: {user_prompt}\n" + "="*40)



# --- 3. 运行主循环 ---
for i in range(5): # 设置最大循环次数
    print(f"--- 循环 {i+1} ---\n")
    
    # 3.1 构建 prompt
    
    
    # 3.2. 调用LLM进行思考
    
    # 模型可能会输出多余的Thought-Action，需要截断
    match = ...
    if match: 
        ...
    
    
    
    print(f"模型输出:\n{llm_output}\n")
    prompt_history.append(llm_output)
    
    # 3.3 解析并执行行动 (一共就两个行动) (使用正则表达式解析并用代码执行)
    action_match = ... 
    # 处理 action 没有匹配上预定义的两个行动的情况
    if not action_match:
        ...

    
    
    
    action_str = ...
    # 处理 action 是要 Finish[最终答案] 的情况
    if action_str.startwith("Finish"):
        ...

        
    # 处理 action 是要工具调用的情况
    # 解析要调用的工具名及其参数
    tool_name = ...
    args_str = ...
    kwargs = ...

    # 使用工具，得到观察
    
    
    
    
    # 3.4 记录观察结果
    observation_str = f"Observation: {observation}"
    print(f"{observation_str}\n" + "="*40)
    prompt_history.append(observation_str)