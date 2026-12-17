"""入口层：命令行多轮对话。

运行：python main.py
退出：输入 q / quit / exit / 退出
"""

from agent import build_agent


EXIT_WORDS: set[str] = {'q', 'quit', 'exit', '退出'}


def main():
    agent = build_agent()
    history = []          # 保存完整消息历史，实现多轮对话
    print('天气助手已启动。输入城市名查天气，如：四川德阳中江、成都、河南开封')
    print(f'输入 {"/".join(sorted(EXIT_WORDS))} 退出。\n')

    while True:
        city = input('你> ').strip()
        if not city:
            continue
        if city.lower() in EXIT_WORDS:
            print('再见！')
            break

        history.append({'role': 'user', 'content': city})
        try:
            result = agent.invoke({'messages': history})
        except Exception as e:
            print(f'出错：{e}\n')
            history.pop()   # 请求失败时撤掉这条，避免污染历史
            continue

        history = result['messages']   # 用返回的完整消息覆盖，模型才能记住上下文
        print('history：',history)
        reply = result['messages'][-1].content
        print(f'助手> {reply}\n')
        print('messages:',result)
        print('messages2:', result['messages'])
        print('messages2:', result['messages'][-1])
        print('messages2:', result['messages'][-1].content)


if __name__ == '__main__':
    main()
