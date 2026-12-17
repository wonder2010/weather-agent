"""Agent 层：创建模型和 agent，对外只暴露 build_agent()。

工具藏在 tools.py 里，调用者（main.py）不需要知道 get_weather 的存在。
"""

import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from tools import get_weather


SYSTEM_PROMPT = (
    '你是一个天气查询助手，和用户进行多轮对话。'
    '用户输入城市名（如"成都"）或天气问题（如"北京天气怎么样"）时，'
    '都必须调用 get_weather 工具查询真实数据，不要凭记忆回答，也不要反问用户。'
    '城市名从用户消息里取；如果用户省略了城市（如"那上海呢"），参考对话历史。'
    '拿到工具结果后，用简洁的中文回答。'
    '用户输入任何包含地名的文字（哪怕是两个地名连在一起），都直接调用工具查询，绝不反问'
    '回答时必须原样保留工具结果里的天气图标（如 ☀️🌧️☁️），不要删除。'

)


def build_agent():
    """创建并返回一个配置好的 agent。整个程序只调用一次，重复复用。"""
    model = ChatOpenAI(
        model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'),
        api_key=os.getenv('OPENAI_API_KEY'),
        base_url=os.getenv('OPENAI_BASE_URL'),
        temperature=0,
    )
    return create_agent(
        model=model,
        tools=[get_weather],
        system_prompt=SYSTEM_PROMPT,
    )
