import re

text = """
Thought: hello, 你好啊[][]()
Thought: 666
Action: Search[华为手机遥遥领先]
Thought: ???
"""

def parse_output(text: str) -> str:
    # Thought: 匹配到 Action: 或文本末尾
    thought_match = re.search(
        pattern=r"Thought:\s*(.*?)(?=(Action:|$))",
        string=text,
        flags=re.DOTALL
    )
    # Action: 匹配到文本末尾
    action_match = re.search(
        pattern=r"Action:\s*(.*?)(?=(\n|$))",
        string=text,
        flags=re.DOTALL
    )
    thought = thought_match.group(1).strip() if thought_match else None
    action = action_match.group(1).strip() if action_match else None
    return thought, action

def parse_action(action: str) -> str:
    match = re.search(r"\s*(\w+)\[(.*?)\]", action, re.DOTALL)
    if match:
        return match.group(1), match.group(2)
    return None, None

thought, action = parse_output(text)
print(parse_action(action))