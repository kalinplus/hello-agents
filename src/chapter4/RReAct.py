import json
import os
from src.chapter4.config import config
from src.chapter4.llm_client import HelloAgentsLLM
from src.chapter4.tools import ToolExecutor, get_default_tool_executor

SYSTOM_PROMPT_TEMPLATE = """
你是一个有外部工具调用能力的智能助手。

# 可用工具
你的可用工具有且仅有：
{tools}

# 输出格式
你必须严格按照 JSON 格式输出，不要输出任何其他内容：
{{
  "thought": "你的思考过程，用于分析目标、拆解规划、思考下一步行动等",
  "action": {{
    "type": "tool" 或 "finish",
    "name": "工具名称（仅当type为tool时）",
    "input": "工具输入参数（仅当type为tool时）",
    "answer": "最终答案（仅当type为finish时）"
  }}
}}

# 约束条件
- 必须输出有效的 JSON 格式，不要输出任何额外文字
- 当 type 为 "tool" 时，必须提供 name 和 input 字段
- 当 type 为 "finish" 时，必须提供 answer 字段
- 当你收集到足够的信息，能够回答用户的最终问题时，将 type 设为 "finish"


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
            # 基本固定。openai库的要求，现在的LLM大多遵循这个规范
            messages = [
                {"role": "user", "content": prompt},
            ]
            response = self.llm_client.think(messages)
            if not response:
                print("[ERROR] 调用 LLM 失败")
                break

            # 3. 解析回复
            thought, action_dict = self._parse_output(response)
            if thought:
                print(f"[INFO] 思考：{thought}")
            if not action_dict:
                print(f"[Warning] 未能解析出有效的 action，流程终止")

            # 4. 执行动作
            action_type, tool_name, tool_input, final_answer = self._parse_action(action_dict)

            if action_type == "finish":
                print(f"\n最终回答：{final_answer}")
                return final_answer
            elif action_type == "tool":
                if not tool_name or not tool_input:
                    print(f"[Warning] 工具调用缺少 name 或 input 参数，跳过本轮循环")
                    continue
                tool_func = self.tool_executor.get_tool(tool_name)
                if not tool_func:
                    print(f"[Warning] 将要被调用的工具 {tool_name} 不存在，跳过本轮循环")
                    continue
                print(f"[INFO] 行动：{tool_name}[{tool_input}]")
                observation = tool_func(tool_input)
            else:
                print(f"[Warning] 未知的 action type: {action_type}，跳过本轮循环")
                continue
            
            # 5. 整合结果
            print(f"[INFO] 观察：{observation}")
            self.history.append(f"Action: {tool_name}[{tool_input}]")
            self.history.append(f"Observation: {observation}")
        
        print("[INFO] 达到最大循环次数，流程终止")
        return None

    def _parse_output(self, text: str) -> tuple:
        """
        解析 LLM 返回的 JSON 格式输出

        Returns:
            (thought, action_dict): thought 是思考内容，action_dict 是解析后的 action 字典
                action_dict 格式: {"type": "tool"|"finish", "name": str, "input": str, "answer": str}
        """
        try:
            data = json.loads(text.strip())
            thought = data.get("thought", "")
            action = data.get("action", {})
            return thought, action
        except json.JSONDecodeError as e:
            print(f"[ERROR] JSON 解析失败: {e}")
            print(f"[DEBUG] 原始输出:\n{text}")
            return None, None

    def _parse_action(self, action_dict: dict) -> tuple:
        """
        从 action 字典中提取工具调用信息

        Returns:
            (action_type, tool_name, tool_input, final_answer)
        """
        action_type = action_dict.get("type", "")

        if action_type == "finish":
            return "finish", None, None, action_dict.get("answer", "")
        elif action_type == "tool":
            return "tool", action_dict.get("name", ""), action_dict.get("input", ""), None
        else:
            return None, None, None, None
    


def main():
    # --- 1. 配置 LLM 客户端 ---
    llm_client = HelloAgentsLLM(config.model_id, config.api_key, config.base_url)

    # 2. 初始化工具执行器
    tool_executor = get_default_tool_executor()

    # 3. 初始化 react agent
    react_agent = ReActAgent(llm_client, tool_executor, max_steps=10)

    # 4. 开始提问
    question = "原神这款游戏的上一个版本有哪些内容？"
    # question = "计算 (123 + 456) × 789/ 12 = ? 的结果"
    react_agent.run(question)

if __name__ == "__main__":
    main()