"""Simple test example for tap functionality."""

from selenium import webdriver
from selenium.webdriver.edge.options import Options
import time


def tap(x, y, driver, delay=1.0):
    """Simple tap function for testing."""
    from selenium.webdriver.common.action_chains import ActionChains

    actions = ActionChains(driver)
    actions.move_by_offset(x, y).click().perform()
    # Reset position
    actions.move_by_offset(-x, -y).perform()
    time.sleep(delay)


def main():
    # 创建Edge驱动
    print("正在启动Edge浏览器...")
    options = Options()
    driver = webdriver.Edge(options=options)

    try:
        # 打开一个测试页面
        print("打开测试页面...")
        driver.get("https://www.google.com")
        time.sleep(2)

        # 获取搜索框的位置（大概在页面中央）
        print("点击页面中央区域...")
        window_width = driver.execute_script("return window.innerWidth")
        window_height = driver.execute_script("return window.innerHeight")

        # 点击页面中央（搜索框位置）
        center_x = window_width // 2
        center_y = window_height // 2

        print(f"执行tap操作: ({center_x}, {center_y})")
        tap(center_x, center_y, driver, delay=2)

        print("测试完成！浏览器将在5秒后关闭...")
        time.sleep(5)

    finally:
        # 关闭浏览器
        driver.quit()
        print("浏览器已关闭")


if __name__ == "__main__":
    main()

