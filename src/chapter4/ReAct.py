import re
import os
from src.chapter4.config import config
from src.chapter4.llm_client import HelloAgentsLLM
from src.chapter4.tools import ToolExecutor, search

SYSTOM_PROMPT_TEMPLATE = """
你是一个有外部工具调用能力的智能助手。

# 可用工具
你的可用工具有且仅有：
{tools}

# 输出格式
严格按照<output>标签内的格式输出：
<output>
Thought: 你的思考过程，用于分析目标、拆解规划、思考下一步行动等。
Action: 你采取的行动，必须是以下格式之一
- `{{tool_name}}[{{tool_inputs}}]`：调用一个可用工具
- `Finish[最终答案]`：当你认为已经获取了足够多的信息用于最终回答时
</output>

# 约束条件
- Thought 和 Action 的输出必须分别各占一行
- 能且仅能输出共两行的一对 Thought-Action 对，禁止少输出或多输出
- 当你收集到足够的信息，能够回答用户的最终问题时，你必须在Action:字段后使用 Finish[最终答案] 来输出最终答案

# 问题
现在，回答以下问题：
问题：{question}
历史记录：{history}
"""

# ReActAgent 的核心是一个循环
# 它不断地“格式化提示词 -> 调用LLM -> 执行动作 -> 整合结果”，直到任务完成或达到最大步数限制
class ReActAgent:
    def __init__(self, llm_client: HelloAgentsLLM, tool_executor: ToolExecutor, max_steps: int = 5):
        self.llm_client = llm_client
        self.tool_executor = tool_executor
        self.max_steps = max_steps
        self.history = []

    def run(self, question: str) -> str:
        """
        运行ReAct智能体来回答一个问题。
        """
        # 预处理
        self.history = []
        current_step = 0
        
        while current_step < self.max_steps:
            current_step += 1
            print(f"\n[INFO] 第 {current_step} 次循环\n")
            # 1. 格式化提示词
            tool_descs = self.tool_executor.get_available_tools()
            prompt = SYSTOM_PROMPT_TEMPLATE.format(
                tools=tool_descs,
                question=question,
                history=self.history
            )

            # 2. 通过 LLM Client 调用 LLM
            # [NOTE] 这里 message 的格式是固定的吗？还是与 self.llm_client 的封装有关？
            messages = [
                {"role": "user", "content": prompt},
            ]
            response = self.llm_client.think(messages)
            if not response:
                print("[ERROR] 调用 LLM 失败")
                break

            # 3. 解析回复
            # [NOTE] 对于正则表达式解析，是能看懂就行，还是也要写一写？
            # 基本的要会。看得懂复杂的，再简单写写。下面的就只是简单水平
            thought, action = self._parse_output(response)
            if thought:
                print(f"[INFO] 思考：{thought}") 
            if not action:
                print(f"[Warning] 未能解析出有效的 action，流程终止")    
            
            # 4. 执行动作
            # 首先检查是否是最终回答
            if action.startswith("Finish"):
                final_answer = re.search(r"Finish\[(.*)\]", string=action, flags=re.DOTALL).group(1)
                print(f"\n最终回答：{final_answer}")
                return final_answer
            
            # 如果不是，则检查是否是工具调用
            # [NOTE] 现在出错都是 continue，如果能把错误也作为 obs 返回，不是更有利于 Agent 纠错吗
            tool_name, tool_arg = self._parse_action(action)
            if tool_name is None or tool_arg is None:
                print(f"[Warning] 未能从 action 中解析出有效的工具调用，跳过本轮循环")
                continue
            tool_func = self.tool_executor.get_tool(tool_name)
            if not tool_func:
                print(f"[Warning] 将要被调用的工具 {tool_name} 不存在，跳过本轮循环")
                continue
            print(f"[INFO] 行动：{tool_name}[{tool_arg}]")
            observation = tool_func(tool_arg)
            
            # 5. 整合结果
            print(f"[INFO] 观察：{observation}")
            self.history.append(f"Action: {action}")
            self.history.append(f"Observation: {observation}")
        
        print("[INFO] 达到最大循环次数，流程终止")
        return None

    def _parse_output(self, text: str) -> str:
        # Thought: 匹配到 Action: 或文本末尾
        thought_match = re.search(
            pattern=r"Thought:\s*(.*?)(?=Action:|$)",
            string=text,
            flags=re.DOTALL
        )
        # Action: 匹配到文本末尾
        action_match = re.search(
            pattern=r"Action:\s*(.*?)(?=\n|$)",
            string=text,
            flags=re.DOTALL
        )
        thought = thought_match.group(1).strip() if thought_match else None
        action = action_match.group(1).strip() if action_match else None
        return thought, action
    
    def _parse_action(self, action: str) -> str:
        match = re.search(r"\s*(\w+)\[(.*?)\]", action, re.DOTALL)
        if match:
            return match.group(1), match.group(2)
        return None, None
    


def main():
    # --- 1. 配置 LLM 客户端 ---
    llm_client = HelloAgentsLLM(config.model_id, config.api_key, config.base_url)

    # 2. 初始化工具执行器
    tool_executor = ToolExecutor()
    search_desc = """
    一个网页搜索引擎。当你需要回答新闻、事实、时事以及各种
    在你的知识库中找不到的信息时，应使用这个工具。
    """
    tool_executor.register_tool('Search', search_desc, search)

    # 3. 初始化 react agent
    react_agent = ReActAgent(llm_client, tool_executor, max_steps=10)

    # 4. 开始提问
    question = "原神这款游戏的上一个版本有哪些内容？"
    react_agent.run(question)

if __name__ == "__main__":
    main()