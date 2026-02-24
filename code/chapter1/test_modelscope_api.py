"""
测试 ModelScope API 调用格式，帮助诊断 400 错误

根据分析，可能的问题：
1. BASE_URL 末尾斜杠导致双斜杠问题
2. MODEL_ID 格式不正确
3. API 调用格式问题
"""

import os
from dotenv import load_dotenv
from openai import OpenAI

# 加载环境变量
load_dotenv("/home/hkl/hello-agents/.env")

API_KEY = os.getenv("API_KEY")
BASE_URL = os.getenv("BASE_URL").rstrip('/')  # 去掉末尾斜杠
MODEL_ID = os.getenv("MODEL_ID")

print("=" * 60)
print("环境配置:")
print("=" * 60)
print(f"API_KEY: {API_KEY[:20]}...")
print(f"BASE_URL: {BASE_URL}")
print(f"MODEL_ID: {MODEL_ID}")
print()

# 测试不同的配置方式
test_configs = [
    {
        "name": "当前配置 (去掉末尾斜杠)",
        "base_url": BASE_URL,
        "model": MODEL_ID,
    },
    {
        "name": "尝试: 只用模型名部分",
        "base_url": BASE_URL,
        "model": MODEL_ID.split('/')[-1] if '/' in MODEL_ID else MODEL_ID,
    },
    {
        "name": "尝试: 用小写模型名",
        "base_url": BASE_URL,
        "model": "qwen3-235b-a22b-instruct",  # 纯小写格式
    },
]

for i, config in enumerate(test_configs, 1):
    print("=" * 60)
    print(f"测试 {i}: {config['name']}")
    print("=" * 60)
    print(f"base_url: {config['base_url']}")
    print(f"model: {config['model']}")

    try:
        client = OpenAI(
            api_key=API_KEY,
            base_url=config['base_url'],
        )

        # 简单测试消息
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "你好"}
        ]

        print(f"\n正在调用 API...")
        response = client.chat.completions.create(
            model=config['model'],
            messages=messages,
            stream=False,
            max_tokens=50,  # 限制输出长度用于测试
        )

        print(f"✓ 成功!")
        print(f"响应: {response.choices[0].message.content}")
        print(f"\n这个配置可用！")
        break

    except Exception as e:
        print(f"✗ 失败: {e}")
        print()

print("\n" + "=" * 60)
print("诊断总结:")
print("=" * 60)
print("""
如果所有测试都失败，可能的原因:
1. API_KEY 无效或过期
2. BASE_URL 不正确 (应该检查 ModelScope 文档确认正确的 endpoint)
3. 模型名称不存在或无法访问
4. 网络连接问题

建议:
1. 访问 ModelScope 控制台确认 API Key 和模型可用性
2. 查看 ModelScope API 文档确认正确的调用格式
3. 尝试使用官方 SDK 而不是 OpenAI 兼容模式
""")
