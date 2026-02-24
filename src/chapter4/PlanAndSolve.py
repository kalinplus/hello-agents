import ast
import re
import time
from src.chapter4.llm_client import HelloAgentsLLM
from src.chapter4.config import config

# 角色设定 + 任务目标 + 输出格式
PLANNER_PROMPT_TEMPLATE = """
你是一个顶级的AI任务规划专家。你的任务是接受用户的问题，并将其拆解为一系列前后逻辑连贯、相互独立的子问题。
你需要将这些子问题以python列表的格式依序输出。你不需要求解任何具体子问题。
你的输出必须是结构化的，因此```python和```作为输出的前后缀是必须的。例如，你的输出格式应为：
```python
["步骤1", "步骤2", ..., "步骤n"]
```

问题: {question}
请开始规划，将问题拆解并输出为子任务列表
"""

class Planner:
    def __init__(self, llm_client):
        self.llm_client = llm_client

    def plan(self, question: str) -> list[str]:
        """
        根据用户问题生成一个行动计划。
        """
        prompt = PLANNER_PROMPT_TEMPLATE.format(question=question)
        
        # 为了生成计划，我们构建一个简单的消息列表
        messages = [{"role": "user", "content": prompt}]
        
        print("--- 正在生成计划 ---")
        # 使用流式输出来获取完整的计划
        response_text = self.llm_client.think(messages=messages) or ""
        
        print(f"[INFO] 计划已生成:\n{response_text}")
        
        # 解析LLM输出的列表字符串
        plan_match = re.search(r"```python(.*?)```", response_text, re.DOTALL)
        if plan_match:
            plan = ast.literal_eval(plan_match.group(1))
            return plan if isinstance(plan, list) else []
        else:
            print(f"LLM未按规定格式返回")
            print(f"原始响应：{response_text}")
            return []



EXECUTOR_PROMPT_TEMPLATE = """
你是一位顶级的AI任务执行专家。你的任务是严格依照给定的计划，一步步地解决问题。
你将收到原始问题、完整计划、到目前为止的历史步骤与结果、以及当前步骤。
请你专注于解决"当前步骤"，并仅输出当前步骤的最终回答。不要输出任何额外的解释或代码等。

# 原始问题
{question}

# 完整计划
{plan}

# 到目前为止的历史步骤和结果
{history}

# 当前步骤
{cur_step}

请仅输出针对“当前步骤”的回答
"""

class Executor:
    def __init__(self, llm_client: HelloAgentsLLM):
        self.llm_client = llm_client

    def execute(self, question: str, plan: list[str]) -> str:
        """
        根据计划，逐步执行并解决问题。
        """
        history = []  # 用于存储历史步骤和结果
        
        print("--- 正在执行计划 ---")
        for i in range(len(plan)):
            time.sleep(1.0)  # 防止请求过快到达限制
            print(f"\n[INFO] 正在执行步骤 {i+1} / {len(plan)}")
            prompt = EXECUTOR_PROMPT_TEMPLATE.format(
                question=question,
                plan=plan,
                history=str(history),
                cur_step=plan[i]
            )
            messages = [{"role": "user", "content": prompt}]
            response_text = self.llm_client.think(messages) or ""

            if not response_text:
                print("[Warning] LLM 无响应，跳过当前步骤")
                continue

            history.append(
                {
                    f"Step {i+1} / {len(plan)}": plan[i],
                    "Result": response_text
                }
            )
            print(f"[INFO] 步骤 {i+1} / {len(plan)} 已完成，结果：{response_text}")
        # 最后一步响应的结果就是最终答案 
        final_answer = response_text
        return final_answer 



# PlanAndSolveAgent 类的设计体现了“组合优于继承”的原则
class PlanAndSolveAgent:
    def __init__(self, llm_client: HelloAgentsLLM):
        self.llm_client = llm_client
        self.planner = Planner(llm_client)
        self.executor = Executor(llm_client)
    
    def run(self, question: str):
        # 1. 利用 planner 规划出计划
        plan = self.planner.plan(question)
        if not plan:
            print("[Warning] Planner 规划计划失败")
            return
        # 2. 利用 executor 执行计划并得到结果
        final_answer = self.executor.execute(question, plan)
        print(f"[INFO] 最终回答：{final_answer}") 

def main():
    llm_client = HelloAgentsLLM(config.model_id, config.api_key, config.base_url)
    plan_and_solve_agent = PlanAndSolveAgent(llm_client)
    question = "一个水果店周一卖出了15个苹果。周二卖出的苹果数量是周一的两倍。周三卖出的数量比周二少了5个。请问这三天总共卖出了多少个苹果？"
    plan_and_solve_agent.run(question)

if __name__ == "__main__":
    main()