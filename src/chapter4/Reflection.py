import time
from typing import List, Dict, Any, Optional
from src.chapter4.llm_client import HelloAgentsLLM
from src.chapter4.config import config

class Memory:
    """
    一个简单的短期记忆模块，用于存储智能体的行动与反思轨迹。
    """

    def __init__(self):
        """
        初始化一个空列表来存储所有记录。
        """
        self.records: List[Dict[str, Any]] = []

    def add_record(self, record_type: str, content: str):
        """
        向记忆中添加一条新记录。

        参数:
        - record_type (str): 记录的类型 ('execution' 或 'reflection')。
        - content (str): 记录的具体内容 (例如，生成的代码或反思的反馈)。
        """
        record = {"type": record_type, "content": content}
        self.records.append(record)
        print(f"📝 记忆已更新，新增一条 '{record_type}' 记录。")

    def get_trajectory(self) -> str:
        """
        将所有记忆记录格式化为一个连贯的字符串文本，用于构建提示词。
        """
        trajectory_parts = []
        for record in self.records:
            if record['type'] == 'execution':
                trajectory_parts.append(f"--- 上一轮尝试 (代码) ---\n{record['content']}")
            elif record['type'] == 'reflection':
                trajectory_parts.append(f"--- 评审员反馈 ---\n{record['content']}")
        
        return "\n\n".join(trajectory_parts)

    def get_last_execution(self) -> Optional[str]:
        """
        获取最近一次的执行结果 (例如，最新生成的代码)。
        如果不存在，则返回 None。
        """
        for record in reversed(self.records):
            if record['type'] == 'execution':
                return record['content']
        return None

# [NOTE] 具体任务相关的内容太多了，不过可以借鉴的是：
# 1. 对于输出的要求和格式：代码必须包含函数签名、文档字符串，并遵循相关标准
# 2. 直接输出代码，不包含额外的解释：对输出的内容格式进行进一步的约束
# 3. 把 query 放在最后
INITIAL_PROMPT_TEMPLATE = """
你是一位资深的Python程序员。请根据以下要求，编写一个Python函数。
你的代码必须包含完整的函数签名、文档字符串，并遵循PEP 8编码规范。

要求: {task}

请直接输出代码，不要包含任何额外的解释。
"""

# [NOTE]  这个 prompt 只能解决改进算法这一类的反思问题。可借鉴的点：
# 1. 对目标清晰的定义：要求效率更高，算法上更优秀
# 2. 对输出的要求：具体、可行的改进算法建议；或者“无需改进”
# 3. 输出约束：无需额外解释
REFLECT_PROMPT_TEMPLATE = """
你是一位极其严格的代码评审专家和资深算法工程师，对代码的性能有极致的要求。
你的任务是审查以下Python代码，并专注于找出其在<strong>算法效率</strong>上的主要瓶颈。

# 原始任务:
{task}

# 待审查的代码:
```python
{code}
```

请分析该代码的时间复杂度，并思考是否存在一种<strong>算法上更优</strong>的解决方案来显著提升性能。
如果存在，请清晰地指出当前算法的不足，并提出具体的、可行的改进算法建议（例如，使用筛法替代试除法）。
如果代码在算法层面已经达到最优，才能且必须回答“无需改进”。

请直接输出你的反馈，不要包含任何额外的解释。
"""

# [NOTE]  这个 prompt 只能解决改进算法这一类的问题。可借鉴的点：
# 1. 给足了上下文（原始任务、上一轮尝试代码、反馈）
# 2. 其他优点类似第一版的初始 prompt
REFINE_PROMPT_TEMPLATE = """
你是一位资深的Python程序员。你正在根据一位代码评审专家的反馈来优化你的代码。

# 原始任务:
{task}

# 你上一轮尝试的代码:
{last_code_attempt}
评审员的反馈：
{feedback}

请根据评审员的反馈，生成一个优化后的新版本代码。
你的代码必须包含完整的函数签名、文档字符串，并遵循PEP 8编码规范。
请直接输出优化后的代码，不要包含任何额外的解释。
"""


class ReflectionAgent:
    def __init__(self, llm_client: HelloAgentsLLM, max_iterations=3):
        self.llm_client = llm_client
        self.memory = Memory()
        self.max_iterations = max_iterations
        
    def run(self, task: str):
        # 1. 进行首轮执行
        init_prompt = INITIAL_PROMPT_TEMPLATE.format(task=task)
        init_message = [{"role": "user", "content": init_prompt}]
        init_response_code = self.llm_client.think(init_message) or ""
        if not init_response_code:
            print(f"[Warning] 未能获取到LLM对于初始代码的回复，终止")
            return
        self.memory.add_record('execution', init_response_code)

        # 2. 进入 反馈-改进 循环
        for i in range(self.max_iterations):
            time.sleep(1)
            print(f"\n--- 第 {i+1} / {self.max_iterations} 轮循环 ---")

            # 2.1 反思和反馈
            last_response_code = self.memory.get_last_execution()
            if last_response_code is None:
                print(f"[Warning] 没有历史代码可以用于反思，终止")
                return
            reflect_prompt = REFLECT_PROMPT_TEMPLATE.format(
                task=task,
                code=last_response_code
            )
            reflect_message = [{"role": "user", "content": reflect_prompt}]
            feedback = self.llm_client.think(reflect_message)
            if not feedback:
                print("[Warning] 未能通过 LLM 调用获取反馈，重试")
                continue
            # 处理终止情况，
            if "无需改进" in feedback:
                print("[Info] 评审员认为算法无需改进，循环终止")
                break
            self.memory.add_record('reflection', feedback)
            
            # 2.2 改进上一轮代码
            refine_prompt = REFINE_PROMPT_TEMPLATE.format(
                task=task,
                last_code_attempt=last_response_code,
                feedback=feedback
            )
            refine_message = [{"role": "user", "content": refine_prompt}]
            refined_code = self.llm_client.think(refine_message)
            if not refined_code:
                print("[Warning] 未能从 LLM 获取改进后的代码，重试")
                continue
            self.memory.add_record('execution', refined_code)

        print(f"[Info] 最终版本代码为 \n {self.memory.get_last_execution()}")

def main():
    llm_client = HelloAgentsLLM(config.model_id, config.api_key, config.base_url) 
    refelction_agent = ReflectionAgent(llm_client)
    task = "编写一个Python函数，找出1到n之间所有的素数 (prime numbers)。"
    refelction_agent.run(task)

if __name__ == "__main__":
    main()