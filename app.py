"""天气助手网页版：Streamlit 界面 + 复用已有的 agent。

运行：python -m .streamlit run app.py
"""

import streamlit as st
import os

for k in ('OPENAI_API_KEY', 'OPENAI_BASE_URL', 'OPENAI_MODEL'):
    if k in st.secrets:
        os.environ[k] = st.secrets[k]


from agent import build_agent
from tools import get_icon_url

st.title('天气查询助手')

@st.cache_resource
def get_agen():
    return build_agent()

agent = get_agen()

# 用 session_state 保存多轮对话
if 'history' not in st.session_state:
    st.session_state['history'] = []  # 传给 agent 的完整消息对象列表
if 'chat' not in st.session_state:
    st.session_state.chat = [] # 用于界面显示的问题/回答文本

print('st:',st.session_state.chat)
#显示之前的对话
for role, text in st.session_state.chat:
    with st.chat_message(role):
        st.write(text)

#底部输入框
city = st.chat_input('输入城市')

if city:
    #显示用户这条消息
    with st.chat_message('user'):
        st.write(city)
    st.session_state.chat.append(('user', city))

    #调用agent查询，带完整历史，实现多轮
    history = st.session_state.history + [{'role':'user','content':city}]
    print('history:',history)
    with st.spinner('查询中...'):
        result = agent.invoke({'messages': history})

    st.session_state.history = result['messages']
    reply = result['messages'][-1].content

    #显示助手回复
    with st.chat_message('assistant'):
        print('st.chat_message:',st.chat_message)
        st.write(reply)
        st.html(f'<img src="{get_icon_url()}" width="80" alt="天气图标">')
    st.session_state.chat.append(('assistant', reply))

    #加日志调试
    with st.expander('调试信息'):
        st.write('输入：',city)
        st.write('消息条数：',len(result['messages']))
        for i, msg in enumerate(result['messages']):
            st.write(f'[{i}]',type(msg).__name__,msg.content)






