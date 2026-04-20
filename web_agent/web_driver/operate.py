"""Device control utilities for web automation using Edge browser."""

import time
from typing import Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import WebDriverException
from web_agent.config.timing import TIMING_CONFIG


from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import WebDriverException
import time


def tap(
        target_id,
        driver: webdriver.Edge,
        delay: float | None = None,
) -> None:
    """
    Click on the specified element by index.
    """
    if delay is None:
        delay = TIMING_CONFIG.device.default_tap_delay

    # 直接在JavaScript中完成查找和点击，不返回DOM元素
    script = """
    const interactiveElements = document.querySelectorAll(
        'a, button, input, select, textarea, [role="button"], [onclick],[aria-pressed],[aria-expanded],[onclick],[data-show-ext],[data-observered],[data-click],[data-action],[style*="cursor: pointer"]'
    );

    const visibleElements = [];
    interactiveElements.forEach((el) => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
            visibleElements.push(el);
        }
    });

    const targetId = arguments[0];
    if (targetId >= 0 && targetId < visibleElements.length) {
        const element = visibleElements[targetId];
        element.scrollIntoView({block: 'center', behavior: 'smooth'});

        // 等待一小段时间确保滚动完成
        setTimeout(() => {
            element.click();
        }, 100);

        return {
            success: true,
            index: targetId,
            tag: element.tagName.toLowerCase(),
            text: (element.innerText || element.value || '').slice(0, 30),
            total: visibleElements.length
        };
    }

    return {
        success: false,
        index: targetId,
        total: visibleElements.length,
        error: 'Index out of range'
    };
    """

    try:
        result = driver.execute_script(script, target_id)
        if result['success']:
            print(f"✓ Clicked [{result['index']}] {result['tag']}: {result['text']}")
        else:
            print(f"✗ Click failed: target_id={result['index']} out of range (total={result['total']})")
    except WebDriverException as e:
        print(f"✗ Click failed on target_id={target_id}: {e}")

    time.sleep(delay)


def double_tap(
        target_id: str,
        driver: webdriver.Edge,
        delay: float | None = None,
) -> None:
    """
    Double click on the specified element by index.
    """
    if isinstance(target_id, str):
        target_id = int(target_id)
    if delay is None:
        delay = TIMING_CONFIG.device.default_double_tap_delay

    script = """
    const interactiveElements = document.querySelectorAll(
        'a, button, input, select, textarea, [role="button"], [onclick],[aria-pressed],[aria-expanded],[onclick],[data-show-ext],[data-observered],[data-click],[data-action],[style*="cursor: pointer"]'
    );

    const visibleElements = [];
    interactiveElements.forEach((el) => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
            visibleElements.push(el);
        }
    });

    const targetId = arguments[0];
    if (targetId >= 0 && targetId < visibleElements.length) {
        const element = visibleElements[targetId];
        element.scrollIntoView({block: 'center'});

        // 触发双击事件
        const event = new MouseEvent('dblclick', {
            view: window,
            bubbles: true,
            cancelable: true
        });
        element.dispatchEvent(event);

        return {
            success: true,
            index: targetId,
            tag: element.tagName.toLowerCase(),
            text: (element.innerText || element.value || '').slice(0, 30),
            total: visibleElements.length
        };
    }

    return {
        success: false,
        index: targetId,
        total: visibleElements.length,
        error: 'Index out of range'
    };
    """

    try:
        result = driver.execute_script(script, target_id)
        time.sleep(0.2)  # 等待双击生效

        if result['success']:
            print(f"✓ Double-clicked [{result['index']}] {result['tag']}: {result['text']}")
        else:
            print(f"✗ Double-click failed: target_id={result['index']} out of range (total={result['total']})")
    except WebDriverException as e:
        print(f"✗ Double-click failed on target_id={target_id}: {e}")

    time.sleep(delay)


def long_press(
        target_id: int,
        driver: webdriver.Edge,
        duration_ms: int = 3000,
        delay: float | None = None,
) -> None:
    """
    Long press (click and hold) on the specified element by index.
    """
    if delay is None:
        delay = TIMING_CONFIG.device.default_long_press_delay

    script = """
    const interactiveElements = document.querySelectorAll(
        'a, button, input, select, textarea, [role="button"], [onclick],[aria-pressed],[aria-expanded],[onclick],[data-show-ext],[data-observered],[data-click],[data-action],[style*="cursor: pointer"]'
    );

    const visibleElements = [];
    interactiveElements.forEach((el) => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0) {
            visibleElements.push(el);
        }
    });

    const targetId = arguments[0];
    const duration = arguments[1];

    if (targetId >= 0 && targetId < visibleElements.length) {
        const element = visibleElements[targetId];
        element.scrollIntoView({block: 'center'});

        // 触发 mousedown 事件
        const mouseDownEvent = new MouseEvent('mousedown', {
            view: window,
            bubbles: true,
            cancelable: true
        });
        element.dispatchEvent(mouseDownEvent);

        // 模拟长按：在指定时间后触发 mouseup
        setTimeout(() => {
            const mouseUpEvent = new MouseEvent('mouseup', {
                view: window,
                bubbles: true,
                cancelable: true
            });
            element.dispatchEvent(mouseUpEvent);
        }, duration);

        return {
            success: true,
            index: targetId,
            tag: element.tagName.toLowerCase(),
            text: (element.innerText || element.value || '').slice(0, 30),
            duration: duration,
            total: visibleElements.length
        };
    }

    return {
        success: false,
        index: targetId,
        total: visibleElements.length,
        error: 'Index out of range'
    };
    """

    try:
        result = driver.execute_script(script, target_id, duration_ms)

        # 等待长按完成（duration + 一点额外时间）
        time.sleep((duration_ms / 1000.0) + 0.3)

        if result['success']:
            print(f"✓ Long-pressed [{result['index']}] {result['tag']} for {result['duration']}ms: {result['text']}")
        else:
            print(f"✗ Long-press failed: target_id={result['index']} out of range (total={result['total']})")
    except WebDriverException as e:
        print(f"✗ Long-press failed on target_id={target_id}: {e}")

    time.sleep(delay)

def input_text(text: str, driver: webdriver.Edge):
    # 获取当前活动元素（焦点元素）
    active_element = driver.switch_to.active_element

    # 清空现有文本
    active_element.clear()

    # 输入新文本
    active_element.send_keys(text)
    time.sleep(TIMING_CONFIG.action.text_input_delay)
def home(driver: webdriver):
    # 对于浏览器，Home操作可以理解为导航到主页或初始页面
    # 这里可以根据需求定制
    from urllib.parse import urlparse

    current_url = driver.current_url
    base_url = f"{urlparse(current_url).scheme}://{urlparse(current_url).netloc}"
    driver.get(base_url)



def swipe():
    pass
#     start_x: int,
#     start_element,
#     end_x: int,
#     end_element,
#     duration_ms: int | None = None,
#     driver: webdriver.Edge | None = None,
#     delay: float | None = None,
# ) -> None:
#     """
#     Swipe/drag from start to end coordinates.
#
#     Args:
#         start_x: Starting X coordinate.
#         start_y: Starting Y coordinate.
#         end_x: Ending X coordinate.
#         end_y: Ending Y coordinate.
#         duration_ms: Duration of swipe in milliseconds (affects smoothness).
#         driver: Selenium WebDriver instance.
#         delay: Delay in seconds after swipe. If None, uses configured default.
#     """
#     if delay is None:
#         delay = TIMING_CONFIG.device.default_swipe_delay
#
#     if duration_ms is None:
#         # Calculate duration based on distance
#         dist_sq = (start_x - end_x) ** 2 + (start_y - end_y) ** 2
#         duration_ms = int(dist_sq / 1000)
#         duration_ms = max(1000, min(duration_ms, 2000))  # Clamp between 1000-2000ms
#
#     try:
#         actions = ActionChains(driver)
#         # Move to start position
#         actions.move_by_offset(start_x, start_y).perform()
#
#         # Perform drag action
#         actions = ActionChains(driver)
#         actions.click_and_hold().perform()
#
#         # Calculate offset from start to end
#         offset_x = end_x - start_x
#         offset_y = end_y - start_y
#
#         # Perform the drag
#         actions = ActionChains(driver)
#         actions.move_by_offset(offset_x, offset_y).perform()
#
#         # Release
#         actions = ActionChains(driver)
#         actions.release().perform()
#
#         # Reset position
#         actions = ActionChains(driver)
#         actions.move_by_offset(-end_x, -end_y).perform()
#
#     except WebDriverException as e:
#         print(f"Swipe failed from ({start_x}, {start_y}) to ({end_x}, {end_y}): {e}")
#
#     time.sleep(delay)


def back(driver: webdriver.Edge, delay: float | None = None) -> None:
    """
    Navigate back in browser history.

    Args:
        driver: Selenium WebDriver instance.
        delay: Delay in seconds after pressing back. If None, uses configured default.
    """
    if delay is None:
        delay = TIMING_CONFIG.device.default_back_delay

    try:
        driver.back()
    except WebDriverException as e:
        print(f"Back navigation failed: {e}")

    time.sleep(delay)


def launch_web(
    url: str, driver: webdriver.Edge | None = None, delay: float | None = None
) -> bool:
    """
    Navigate to a URL or launch a website.

    Args:
        url: The URL to navigate to. Can be a full URL or a key from APP_PACKAGES.
        driver: Selenium WebDriver instance.
        delay: Delay in seconds after launching. If None, uses configured default.

    Returns:
        True if navigation was successful, False otherwise.
    """
    if delay is None:
        delay = TIMING_CONFIG.device.default_launch_delay

    # Check if url is a key in APP_PACKAGES (for compatibility)

    target_url = url

    # Ensure URL has a scheme
    if not target_url.startswith(('http://', 'https://')):
        target_url = 'https://' + target_url

    try:
        # user_data_dir = r"C:\Users\你的用户名\AppData\Local\Microsoft\Edge\User Data"
        # edge_options.add_argument(f"--user-data-dir={user_data_dir}")
        # edge_options.add_argument("--profile-directory=Default")

        driver.get(target_url)
        time.sleep(delay)
        return True
    except WebDriverException as e:
        print(f"Failed to navigate to {target_url}: {e}")
        return False


def scroll(
    direction: str = "down",
    amount: int = 300,
    driver: webdriver.Edge | None = None,
    delay: float | None = None,
) -> None:
    """
    Scroll the page in the specified direction.

    Args:
        direction: Direction to scroll ('up', 'down', 'left', 'right').
        amount: Amount to scroll in pixels.
        driver: Selenium WebDriver instance.
        delay: Delay in seconds after scrolling.
    """
    if delay is None:
        delay = TIMING_CONFIG.device.default_swipe_delay

    scroll_script = {
        'down': f"window.scrollBy(0, {amount});",
        'up': f"window.scrollBy(0, -{amount});",
        'right': f"window.scrollBy({amount}, 0);",
        'left': f"window.scrollBy(-{amount}, 0);",
    }

    try:
        if direction in scroll_script:
            driver.execute_script(scroll_script[direction])
        else:
            print(f"Invalid scroll direction: {direction}")
    except WebDriverException as e:
        print(f"Scroll failed: {e}")

    time.sleep(delay)


def create_driver(
    headless: bool = False,
    window_size: tuple[int, int] = (1920, 1080),
    user_data_dir: Optional[str] = None,
) -> webdriver.Edge:
    """
    Create and configure an Edge WebDriver instance.

    Args:
        headless: Run browser in headless mode.
        window_size: Browser window size as (width, height).
        user_data_dir: Path to user data directory for persistent sessions.

    Returns:
        Configured Edge WebDriver instance.
    """
    options = Options()

    if headless:
        options.add_argument('--headless')

    options.add_argument(f'--window-size={window_size[0]},{window_size[1]}')

    if user_data_dir:
        options.add_argument(f'--user-data-dir={user_data_dir}')

    # Additional useful options
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option('excludeSwitches', ['enable-automation'])
    options.add_experimental_option('useAutomationExtension', False)

    driver = webdriver.Edge(options=options)
    return driver


def close_driver(driver: webdriver.Edge) -> None:
    """
    Close the WebDriver instance.

    Args:
        driver: Selenium WebDriver instance to close.
    """
    try:
        driver.quit()
    except WebDriverException as e:
        print(f"Failed to close driver: {e}")


def get_window_size(driver: webdriver.Edge) -> tuple[int, int]:
    """
    Get the current window size.

    Args:
        driver: Selenium WebDriver instance.

    Returns:
        Tuple of (width, height).
    """
    size = driver.get_window_size()
    return (size['width'], size['height'])


def set_window_size(
    driver: webdriver.Edge, width: int, height: int
) -> None:
    """
    Set the window size.

    Args:
        driver: Selenium WebDriver instance.
        width: Window width in pixels.
        height: Window height in pixels.
    """
    driver.set_window_size(width, height)
def get_DOM(driver: webdriver.Edge)-> str:
    dom_source = driver.page_source
    return dom_source