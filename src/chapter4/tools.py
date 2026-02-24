import os
import requests
from typing import Dict, Any
from src.chapter4.config import config


class ToolExecutor:
    """
    一个工具执行器，负责管理和执行工具。
    """
    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}

    def register_tool(self, name: str, description: str, func: callable):
        """
        向工具箱中注册一个新工具。
        """
        if name in self.tools:
            print(f"[Warning] 工具 {name} 已存在于工具箱中，将被覆盖")
        else:
            self.tools[name] = {
                "description": description,
                "func": func
            }
            print(f"[INFO] 工具 {name} 成功注册")

    def get_tool(self, name: str) -> callable:
        """
        根据名称获取一个工具的执行函数。
        """
        return self.tools.get(name, {}).get('func')

    def get_available_tools(self) -> str:
        """
        获取所有可用工具的格式化描述字符串。
        """
        return "\n".join(
            f"- {name}: {info['description']}" 
            for name, info in self.tools.items()
        )

def search(query: str) -> str:
    """
    一个基于Serper.dev的实战网页搜索引擎工具。
    它会智能地解析搜索结果，优先返回直接答案或知识图谱信息。
    """
    print(f"[INFO] 正在执行 [Serper] 网页搜索: {query}")
    try:
        api_key = config.serper_api_key
        if not api_key:
            return "错误:SERPER_API_KEY 未在 .env 文件中配置。"

        # Serper API 配置
        url = "https://google.serper.dev/search"
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }
        params = {
            "q": query,
            "gl": "cn",  # 国家代码
            "hl": "zh-cn", # 语言代码
            "num": 10     # 返回结果数量
        }

        # 发送 POST 请求
        response = requests.post(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        results = response.json()

        # 智能解析:优先寻找最直接的答案
        # 1. 检查 answerBox (直接答案框)
        if "answerBox" in results:
            answer_box = results["answerBox"]
            if "answer" in answer_box:
                return answer_box["answer"]
            elif "snippet" in answer_box:
                return answer_box["snippet"].replace("\\n", " ")
            elif "snippetHighlighted" in answer_box:
                return answer_box["snippetHighlighted"]

        # 2. 检查 knowledgeGraph (知识图谱)
        if "knowledgeGraph" in results:
            kg = results["knowledgeGraph"]
            parts = []
            if "title" in kg:
                title = kg["title"]
                entity_type = kg.get("type", "")
                if entity_type:
                    parts.append(f"{title}: {entity_type}")
            if "description" in kg:
                parts.append(kg["description"])
            if "attributes" in kg:
                for attr, value in kg["attributes"].items():
                    parts.append(f"{kg.get('title', '')} {attr}: {value}")
            if parts:
                return " ".join(parts)

        # 3. 检查有机搜索结果
        if "organic" in results and results["organic"]:
            # 返回前三个有机结果的摘要
            snippets = []
            for i, res in enumerate(results["organic"][:3]):
                title = res.get('title', '')
                snippet = res.get('snippet', '')
                link = res.get('link', '')
                if snippet:
                    snippets.append(f"[{i+1}] {title}\n{snippet}")
            if snippets:
                return "\n\n".join(snippets)

        return f"[WARNING] 对不起，没有找到关于 '{query}' 的信息。"

    except requests.exceptions.RequestException as e:
        return f"[ERROR] 网络请求错误: {e}"
    except Exception as e:
        return f"[ERROR] 搜索时发生错误: {e}"

def calculator(expr: str) -> str:
    allowed = set("0123456789+-*/(). ")
    if all(c in allowed for c in expr):
        try:
            return str(eval(expr))
        except Exception as e:
            return f"[Error] 计算错误：{e}"
    return "表达式包含非法字符"

def test():
    # 1. 初始化工具执行器
    tool_executor = ToolExecutor()

    # 2. 注册搜索工具
    # 这里的 description 不一定要和函数中的 docstring 相同
    # [NOTE] 应该遵循工具 prompt 的一定原则？to learn
    # [NOTE] 思考：如果工具的注册没有放在代码里，而是在文件里，是不是有点像 skills 的渐进式披露
    search_desc = """
    一个网页搜索引擎。当你需要回答新闻、事实、时事以及各种
    在你的知识库中找不到的信息时，应使用这个工具。
    """
    tool_executor.register_tool('Search', search_desc, search)

    # 3. 打印可用的工具
    print(f"[INFO] available tools: {tool_executor.get_available_tools()}")

    # 4. 智能体的 Action 调用 tool。使用实时信息来测试
    print("=== 测试对 Action: Search[英伟达最新的GPU型号是什么？]的响应 ===")
    tool_name = "Search"
    tool_input = "英伟达最新的GPU型号是什么？"
    tool_func = tool_executor.get_tool(tool_name)
    if tool_func:
        obs = tool_func(tool_input)
        print(f"[INFO] 观察: \n {obs}")
    else:
        print(f"[Error] 未找到名为 {tool_name} 的工具")

    return obs


def get_default_tool_executor() -> ToolExecutor:
    """
    返回一个初始化并注册好所有默认工具的工具执行器。

    Returns:
        ToolExecutor: 已注册所有默认工具的工具执行器
    """
    tool_executor = ToolExecutor()

    # 注册搜索工具
    search_desc = """
    一个网页搜索引擎。当你需要回答新闻、事实、时事以及各种
    在你的知识库中找不到的信息时，应使用这个工具。
    """
    tool_executor.register_tool('Search', search_desc, search)

    # 注册计算器工具
    calculator_desc = """
    一个计算器。当你需要进行数学计算、表达式求解时，应使用这个工具
    """
    tool_executor.register_tool('Calculator', calculator_desc, calculator)

    return tool_executor
    
if __name__ == '__main__':
    test()