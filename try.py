"""Test example for simulating do() action to open Google and click."""

import time
from time import sleep

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options

# 导入我们写好的模块
from web_agent.web_driver.operate import create_driver, close_driver, get_window_size,get_DOM
from web_agent.actions.handler import ActionHandler, parse_action


def main():
    # 创建Edge驱动
    print("正在启动Edge浏览器...")
    driver = create_driver(window_size=(1920, 1080))

    try:

        # 创建ActionHandler
        handler = ActionHandler(driver)
        # 模拟第一个do()动作：打开Google
        do_string_1 = "do(action='Launch', url='www.jd.com')"
        action_1 = parse_action(do_string_1)
        result_1 = handler.execute(action_1)
        # 等待页面加载
        time.sleep(2)
        print("步骤2")
        do_string_2 = "do(action='Take_over')"
        action_2 = parse_action(do_string_2)
        result_2 = handler.execute(action_2)
        time.sleep(10)

        #
        do_string_2 = "do(action='Tap', target_id='15')"
        action_2 = parse_action(do_string_2)
        result_2 = handler.execute(action_2)
        time.sleep(2)
        #
        #
        print("\n=== 步骤3: 输入文本 ===")
        do_string_3 = f"do(action='Input', text='热水壶?')"
        action_3 = parse_action(do_string_3)
        result_3 = handler.execute(action_3)
        #
        time.sleep(2)
        #
        do_string_3 = f"do(action='Tap', target_id='16')"
        action_3 = parse_action(do_string_3)
        result_3 = handler.execute(action_3)


        time.sleep(60)
        # 模拟finish()动作
        print("\n=== 步骤3: 完成任务 ===")
        finish_string = "finish(message='Successfully clicked Add Shortcut button')"
        print(f"执行动作字符串: {finish_string}")

        action_3 = parse_action(finish_string)
        print(f"解析后的动作: {action_3}")

        result_3 = handler.execute(action_3)
        print(f"执行结果: success={result_3.success}, should_finish={result_3.should_finish}")
        print(f"完成消息: {result_3.message}")



    except Exception as e:
        print(f"\n发生错误: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # 关闭浏览器
        print("\n正在关闭浏览器...")
        close_driver(driver)
        print("测试完成！")


if __name__ == "__main__":
    main()