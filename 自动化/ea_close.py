"""
EA Order Closing Automation
============================
用途: 自动化逐个搜索EA单号，点击"关闭"按钮，并记录失败的单号。

使用前请修改以下配置项 (CONFIG 区域):
- RETURN_URL: 搜索/列表页面的 URL
- SEARCH_INPUT_LOCATOR: 搜索框的定位方式
- SEARCH_BUTTON_LOCATOR: 搜索按钮的定位方式（如无需点击可留空）
- CLOSE_BUTTON_LOCATOR: 关闭按钮的定位方式
- SEARCH_RESULT_LOCATOR: 搜索结果加载完成的标志元素（用于等待结果就绪）
"""
import sys
import time
import logging

from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)

# ─────────────────────────────────────────────
#  CONFIG — 根据你的网站实际情况修改这里
# ─────────────────────────────────────────────

RETURN_URL = "https://fssc.infore.com/exp/requisition-close/list"

SEARCH_INPUT_LOCATOR  = (By.XPATH, "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[2]/div/div/div[1]/div[1]/div[1]/span/label/input")
SEARCH_BUTTON_LOCATOR = None   # 如搜索框回车即可，设为 None
CLOSE_BUTTON_LOCATOR  = (By.XPATH, "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[3]/div/div[2]/div/div/div[1]/div[1]/div[4]/span/button")

# 搜索后用来判断"结果已加载完毕"的元素（表格第一行 或 全选checkbox 均可）
# 如果不需要等待，设为 None（退化为 sleep 等待）
SEARCH_RESULT_LOCATOR = (By.XPATH, "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[3]/div/div[2]/div/div/div[3]/div/div/div[1]/table/thead/tr/th[1]/div/label/input")

WAIT_TIMEOUT   = 10    # 每个元素的最长等待秒数
RETRY_COUNT    = 2     # 关闭失败后重试次数
SLEEP_BETWEEN  = 1.0   # 操作间隔秒数（防止请求过快）


PRE_CLOSE_STEPS = [
    # ── 步骤 全选 ──
    {
        "name":    "步骤1（待填写）",
        "locator": (By.XPATH, "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[3]/div/div[2]/div/div/div[3]/div/div/div[1]/table/thead/tr/th[1]/div/label/input"),
        "enabled": True,
    },

    # ── 步骤 2 ──
    {
        "name":    "步骤2（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'步骤2按钮文字')]"),
        "enabled": False,
    },

    # ── 步骤 3 ──
    {
        "name":    "步骤3（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'步骤3按钮文字')]"),
        "enabled": False,
    },

    # ── 步骤 4 ──
    {
        "name":    "步骤4（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'步骤4按钮文字')]"),
        "enabled": False,
    },

    # ── 步骤 5 ──
    {
        "name":    "步骤5（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'步骤5按钮文字')]"),
        "enabled": False,
    },
]

POST_CLOSE_STEPS = [
    # ── 关闭后步骤 1（确认弹窗）──
    {
        "name":    "关闭后步骤1（待填写）",
        "locator": (By.XPATH, "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[3]/div/div[2]/div/div[2]/div[2]/div/button[2]"),
        "enabled": True,
    },

    # ── 关闭后步骤 2 ──
    {
        "name":    "关闭后步骤2（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'关闭后步骤2按钮文字')]"),
        "enabled": False,
    },

    # ── 关闭后步骤 3 ──
    {
        "name":    "关闭后步骤3（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'关闭后步骤3按钮文字')]"),
        "enabled": False,
    },

    # ── 关闭后步骤 4 ──
    {
        "name":    "关闭后步骤4（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'关闭后步骤4按钮文字')]"),
        "enabled": False,
    },

    # ── 关闭后步骤 5 ──
    {
        "name":    "关闭后步骤5（待填写）",
        "locator": (By.XPATH, "//button[contains(text(),'关闭后步骤5按钮文字')]"),
        "enabled": False,
    },
]


# ─────────────────────────────────────────────
#  EA 单号列表
# ─────────────────────────────────────────────

EA_LIST = [
    "EA20260103000086", "EA20260103000088",
    "EA20260103000089", "EA20260103000096", "EA20260103000097",
    "EA20260103000108", "EA20260103000109", "EA20260103000110",
    "EA20260103000113", "EA20260103000121", "EA20260103000122",
    "EA20260103000126", "EA20260103000130", "EA20260103000131",
    "EA20260103000132", "EA20260103000133", "EA20260103000135",
    "EA20260103000139", "EA20260103000140", "EA20260103000144",
    "EA20260103000145", "EA20260103000146", "EA20260103000147",
    "EA20260103000149", "EA20260103000153", "EA20260103000157",
    "EA20260103000158", "EA20260103000162", "EA20260103000164",
    "EA20260103000165", "EA20260103000169", "EA20260103000171",
    "EA20260103000174", "EA20260103000175", "EA20260103000177",
    "EA20260103000183", "EA20260103000184", "EA20260103000190",
    "EA20260103000191", "EA20260103000193", "EA20260103000194",
    "EA20260103000197", "EA20260103000200", "EA20260103000204",
    "EA20260103000205", "EA20260103000212", "EA20260103000217",
    "EA20260103000230", "EA20260103000231", "EA20260103000232",
    "EA20260103000239", "EA20260103000241", "EA20260103000247",
    "EA20260103000259", "EA20260103000260", "EA20260103000270",
    "EA20260103000276", "EA20260103000287", "EA20260103000288",
    "EA20260103000291", "EA20260103000295", "EA20260103000297",
    "EA20260103000312", "EA20260103000322", "EA20260103000337",
    "EA20260103000356",
]

# ─────────────────────────────────────────────
#  日志配置
# ─────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(stream=sys.stdout),
        logging.FileHandler("ea_close_log.txt", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# Windows 控制台强制 UTF-8，避免 emoji 乱码
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


# ─────────────────────────────────────────────
#  核心函数
# ─────────────────────────────────────────────

# 统一捕获的异常类型
_CATCH = (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)


def wait_for(driver, locator, timeout=WAIT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located(locator)
    )


def wait_clickable(driver, locator, timeout=WAIT_TIMEOUT):
    return WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable(locator)
    )


def clear_react_input(element):
    """清空 React 受控输入框（.clear() 不触发 onChange，需用键盘选全删除）"""
    element.send_keys(Keys.CONTROL + "a")
    element.send_keys(Keys.DELETE)


def go_back_to_start(driver):
    """返回起始页并等待搜索框可交互，确保页面真正就绪"""
    driver.get(RETURN_URL)
    try:
        wait_clickable(driver, SEARCH_INPUT_LOCATOR)
    except TimeoutException:
        # 极端情况下页面加载很慢，给一次额外等待
        time.sleep(SLEEP_BETWEEN * 2)


def try_close_ea(driver, ea_number):
    for attempt in range(1, RETRY_COUNT + 2):
        try:
            log.info(f"[{ea_number}] 第 {attempt} 次尝试")

            # ── A. 搜索 EA 单号 ──────────────────────────────
            search_box = wait_clickable(driver, SEARCH_INPUT_LOCATOR)
            clear_react_input(search_box)           # 修复：React 输入框正确清空
            search_box.send_keys(ea_number)
            time.sleep(0.3)

            if SEARCH_BUTTON_LOCATOR:
                wait_clickable(driver, SEARCH_BUTTON_LOCATOR).click()
            else:
                search_box.send_keys(Keys.RETURN)

            # 等待搜索结果加载完毕（而非固定 sleep）
            if SEARCH_RESULT_LOCATOR:
                wait_for(driver, SEARCH_RESULT_LOCATOR)
            else:
                time.sleep(SLEEP_BETWEEN)

            # ── B. 关闭前步骤（PRE_CLOSE_STEPS）─────────────
            for step in [s for s in PRE_CLOSE_STEPS if s["enabled"]]:
                log.info(f"[{ea_number}]   -> {step['name']}")
                wait_clickable(driver, step["locator"]).click()
                time.sleep(SLEEP_BETWEEN)

            # ── C. 点击"关闭"按钮 ────────────────────────────
            log.info(f"[{ea_number}]   -> 点击关闭")
            wait_clickable(driver, CLOSE_BUTTON_LOCATOR).click()

            # ── D. 关闭后步骤（POST_CLOSE_STEPS）─────────────
            # 每一步均用 wait_clickable 等待，不依赖固定 sleep
            for step in [s for s in POST_CLOSE_STEPS if s["enabled"]]:
                log.info(f"[{ea_number}]   -> {step['name']}")
                wait_clickable(driver, step["locator"]).click()
                time.sleep(SLEEP_BETWEEN)

            log.info(f"[{ea_number}] [OK] 关闭成功")
            return True

        except _CATCH as e:
            log.warning(f"[{ea_number}] 第 {attempt} 次异常: {type(e).__name__}: {e}")

        if attempt <= RETRY_COUNT:
            log.info(f"[{ea_number}] 返回起始页重试...")
            go_back_to_start(driver)

    return False


# ─────────────────────────────────────────────
#  主流程
# ─────────────────────────────────────────────

def main(driver):
    """
    主函数：接收已登录的 driver，遍历 EA 列表执行关闭操作。
    driver 由外部（你的登录脚本）传入，保持登录状态。
    """
    failed_list = []
    total = len(EA_LIST)

    log.info(f"开始处理，共 {total} 条 EA 单")
    go_back_to_start(driver)

    for idx, ea in enumerate(EA_LIST, 1):
        log.info(f"--- ({idx}/{total}) 处理: {ea}")
        success = try_close_ea(driver, ea)
        if not success:
            failed_list.append(ea)
            log.error(f"[{ea}] [FAIL] 最终关闭失败，已记录")

        go_back_to_start(driver)
        time.sleep(SLEEP_BETWEEN)

    log.info("=" * 50)
    log.info(f"处理完成。成功: {total - len(failed_list)}  失败: {len(failed_list)}")
    if failed_list:
        log.error("以下 EA 单关闭失败:")
        for ea in failed_list:
            log.error(f"  {ea}")
    else:
        log.info("所有 EA 单均已成功关闭！")
    log.info("=" * 50)

    return failed_list


# ─────────────────────────────────────────────
#  入口（独立运行时使用，一般由登录脚本调用 main()）
# ─────────────────────────────────────────────

if __name__ == "__main__":
    options = webdriver.EdgeOptions()
    # options.add_argument("--headless")  # 需要无头模式时取消注释
    driver = webdriver.Edge(options=options)

    try:
        driver.get(RETURN_URL)
        input("请手动完成登录，然后按回车继续...")

        failed = main(driver)

        print("\n【关闭失败的 EA 单】")
        if failed:
            for ea in failed:
                print(ea)
        else:
            print("（无）")

    finally:
        driver.quit()
