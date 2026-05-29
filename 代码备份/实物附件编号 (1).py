"""
自动化填报工具 - Edge 浏览器版
依赖安装: pip install selenium
Edge WebDriver 由 selenium >= 4.6 自动管理，无需手动下载
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.edge.options import Options

#cmd后台打开浏览器debug模式
import subprocess


cmd = r'"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\edge_selenium"'


subprocess.Popen(cmd)

time.sleep(3)


print("Edge 已启动 Debug 模式")


# ================================================================
#  配置区域 — 请根据实际网站修改下方内容
# ================================================================



#TARGET_URL = "https://fssc.infore.com/hsae/account/voucher-print/list"  # ← 改为目标网站地址

# 如果想附加到已登录的 Edge（推荐，避免重复登录），请先用以下命令启动 Edge：
#   "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222
# 然后把 ATTACH_TO_RUNNING_EDGE 改为 True
ATTACH_TO_RUNNING_EDGE = True
DEBUGGER_ADDRESS = "127.0.0.1:9222"

from selenium import webdriver
from selenium.webdriver.edge.options import Options

TARGET_URL = "https://fssc.infore.com/hsae/account/voucher-print/list"  # ← 改成你的网址

# 第一步：先在终端运行这行命令启动 Edge（只需一次）
# "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222

options = Options()
options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")



from selenium.webdriver.edge.service import Service
service = Service(executable_path=r"C:\Users\lvpeng1\Desktop\自动化\msedgedriver.exe")
driver = webdriver.Edge(service=service, options=options)



#driver = webdriver.Edge(options=options)
driver.get(TARGET_URL)  # 在已有的 Edge 窗口里跳转到目标网址




# ---- XPath 配置 ----
# 获取方法：F12 → 左上角箭头点击元素 → Elements 面板右键高亮行 → Copy → Copy XPath
XPATHS = {

    # ── 主体 ─────────────────────────────────────────────────────
    # 1. 点击打开主体选择弹窗/下拉的那个框（选择框本身，不是输入框）
    "主体选择框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[1]/span[2]/span/label/div[1]/i",

    # 2. 弹出后，用来输入搜索词的那个搜索框
    "主体搜索框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[2]/div/div[2]/div[2]/div/div/div[1]/div[2]/div[1]/div[2]/span[2]/span/label/input",

    # 3. 搜索结果里出现主体名字的那个元素（双击选中）
    #    {value} 会被自动替换为你输入的主体名称
    "主体搜索结果": "//span[normalize-space(text())='{value}']",

    # ── 日期 ─────────────────────────────────────────────────────
    # 4. 点击打开日期选择器的那个框
    "日期选择框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[2]/span[1]",

    # 5. 日历弹出后，向前（上个月）翻页的那个按钮（通常是 < 或 ‹ 箭头）
    "日期退回按钮": "/html/body/div[4]/div[2]/div/div[1]/a[2]/i",
    
    #"日期退回按钮": "//button[contains(@class,'prev') or @aria-label='上个月']",

    # 6. 日历上的 1 号（精确匹配，不含 10/11/12/21/31 等）
    #    如果点到了错误的格，可改为更具体的路径，如 //table[@class='...']//td[...]
    "日历1号": "//td[normalize-space(text())='1' and not(contains(@class,'disabled'))]",

    # ── 单据编号 ─────────────────────────────────────────────────
    # 7. 单据编号输入框
    "单据编号输入框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[4]/span[1]",

    # ── 可选 ─────────────────────────────────────────────────────
    # 8. 每条单据循环前需要点击的按钮（如"新增"），不需要则留空 ""
    "每次循环前点击的按钮": "",
}

# ---- 时间参数 ----
WAIT_TIMEOUT = 15    # 等待元素出现最长秒数
ACTION_DELAY = 0.8   # 每步操作后停顿（秒），太快容易出错可加大

# ================================================================
#  以下为程序逻辑，一般不需要修改
# ================================================================


def click_el(wait, xpath, delay=None):
    """等待元素可点击后点击"""
    el = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
    el.click()
    time.sleep(delay or ACTION_DELAY)
    return el


def clear_and_type(wait, xpath, text, delay=None):
    el = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
    ActionChains(driver).click(el).send_keys(text).perform()
    time.sleep(delay or ACTION_DELAY)
    return el


#def clear_and_type(wait, xpath, text, delay=None):
#    """找到输入框，清空，输入文字"""
#    el = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
#    el.click()
#    el.send_keys(Keys.CONTROL + "a")
#    el.send_keys(Keys.DELETE)
#    el.send_keys(text)
#    time.sleep(delay or ACTION_DELAY)
#    return el


def run_automation(entity: str, doc_numbers: list, log):
    #driver = None
    #try:
    #    options = Options()
    #    if ATTACH_TO_RUNNING_EDGE:
    #        options.add_experimental_option("debuggerAddress", DEBUGGER_ADDRESS)
    #        log("正在附加到已运行的 Edge 浏览器...")
    #    else:
    #        log("正在启动新的 Edge 浏览器窗口...")
#
    #    driver = webdriver.Edge(options=options)
    #    if not ATTACH_TO_RUNNING_EDGE:
    #        driver.maximize_window()
    #        log(f"正在打开网站: {TARGET_URL}")
    #        driver.get(TARGET_URL)
    #        time.sleep(2)

        wait = WebDriverWait(driver, WAIT_TIMEOUT)
        actions = ActionChains(driver)

        # 退回次数固定 = 当前月份 - 2
        current_month = datetime.datetime.now().month
        back_clicks = current_month - 2
        log(f"当前月份: {current_month}，退回 {back_clicks} 次")

        success_count = 0
        fail_list = []

        for idx, doc_num in enumerate(doc_numbers):
            doc_num = doc_num.strip()
            if not doc_num:
                continue

            log(f"\n[{idx + 1}/{len(doc_numbers)}] 处理单据: {doc_num}")

            try:
                # ── 可选：循环前点击按钮 ──────────────────────────
                driver.refresh()
                time.sleep(2)
                log("-> 已刷新页面")
                
                #if XPATHS["每次循环前点击的按钮"]:
                #    click_el(wait, XPATHS["每次循环前点击的按钮"])
                #    log("  → 已点击循环前按钮")

                # ── Step 1：主体 ──────────────────────────────────
                # 1a. 点击主体选择框，打开弹窗
                log(f"  → 点击主体选择框")
                click_el(wait, XPATHS["主体选择框"])
                time.sleep(3)

                # 1b. 在搜索框里输入主体名称
                log(f"  → 在搜索框输入: {entity}")
                clear_and_type(wait, XPATHS["主体搜索框"], entity)
                time.sleep(3)

                # 1c. 双击搜索结果里含主体名的元素
                result_xpath = XPATHS["主体搜索结果"].replace("{value}", entity)
                result_el = wait.until(
                    EC.element_to_be_clickable((By.XPATH, result_xpath))
                )
                actions.double_click(result_el).perform()
                log(f"  → 已双击选中主体: {entity}")
                time.sleep(ACTION_DELAY)
                time.sleep(2)

                # ── Step 2：日期 ──────────────────────────────────
                # 2a. 点击日期选择框，打开日历
                log(f"  → 点击日期选择框")
                click_el(wait, XPATHS["日期选择框"])
                time.sleep(2)

                # 2b. 点击退回按钮，翻到目标月份
                log(f"  → 退回 {back_clicks} 个月")
                for n in range(back_clicks):
                    click_el(wait, XPATHS["日期退回按钮"], delay=0.3)
                    log(f"     退回第 {n + 1} 次")
                time.sleep(0.5)

                # 2c. 点击日历上精确的"1"号
                log(f"  → 点击日历 1 号")
                click_el(wait, XPATHS["日历1号"])
                time.sleep(2)

                # ── Step 3：单据编号 ──────────────────────────────
                log(f"  → 输入单据编号: {doc_num}")
                doc_inp = clear_and_type(wait, XPATHS["单据编号输入框"], doc_num, delay=0.3)
                doc_inp.send_keys(Keys.RETURN)
                time.sleep(ACTION_DELAY)
                time.sleep(2)

                log(f"  ✓ 完成")
                success_count += 1

            except Exception as e:
                log(f"  ✗ 失败: {e}")
                fail_list.append(doc_num)

        # ── 汇总 ─────────────────────────────────────────────────
        log(f"\n{'=' * 40}")
        log(f"完成: {success_count} 条成功")
        if fail_list:
            log(f"失败 {len(fail_list)} 条: {', '.join(fail_list)}")
        else:
            log("全部处理成功！")

    #except Exception as e:
    #    log(f"\n✗ 程序发生严重错误: {e}")
    #finally:
    #    # 保持浏览器打开方便检查；如需自动关闭请取消下行注释
    #    # if driver: driver.quit()
    #    pass


# ================================================================
#  GUI
# ================================================================

class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("自动化填报工具")
        root.geometry("520x650")
        root.resizable(True, True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self._build()

    def _build(self):
        f = ttk.Frame(self.root, padding=12)
        f.grid(sticky="nsew")
        f.columnconfigure(1, weight=1)
        f.rowconfigure(5, weight=1)

        # 主体
        ttk.Label(f, text="主体:").grid(row=0, column=0, sticky="w", pady=6)
        self.entity_var = tk.StringVar()
        ttk.Entry(f, textvariable=self.entity_var).grid(
            row=0, column=1, sticky="ew", pady=6, padx=(8, 0))

        # 单据编号
        ttk.Label(f, text="单据编号\n(每行一个):").grid(
            row=1, column=0, sticky="nw", pady=6)
        self.doc_box = scrolledtext.ScrolledText(f, height=10, width=38)
        self.doc_box.grid(row=1, column=1, sticky="ew", pady=6, padx=(8, 0))

        # 按钮行
        btn_frame = ttk.Frame(f)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=8)
        self.start_btn = ttk.Button(
            btn_frame, text="  确  定  ", command=self._start)
        self.start_btn.pack(side="left", padx=6)
        ttk.Button(btn_frame, text="清空日志",
                   command=self._clear_log).pack(side="left", padx=6)

        # 日志
        ttk.Label(f, text="运行日志:").grid(
            row=3, column=0, columnspan=2, sticky="w")
        self.log_box = scrolledtext.ScrolledText(
            f, height=12, state="disabled", background="#1e1e1e",
            foreground="#d4d4d4", font=("Consolas", 9))
        self.log_box.grid(row=4, column=0, columnspan=2,
                          sticky="nsew", pady=(2, 0))
        f.rowconfigure(4, weight=1)

    def _log(self, msg: str):
        self.log_box.configure(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state="disabled")

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state="disabled")

    def _start(self):
        entity = self.entity_var.get().strip()
        raw = self.doc_box.get("1.0", tk.END).strip()

        if not entity:
            messagebox.showwarning("提示", "请输入主体名称"); return
        if not raw:
            messagebox.showwarning("提示", "请输入至少一个单据编号"); return

        doc_numbers = [line.strip() for line in raw.splitlines() if line.strip()]
        back = datetime.datetime.now().month - 2

        self._clear_log()
        self._log(f"主体: {entity}  退回月数: {back}  单据数量: {len(doc_numbers)}")
        self.start_btn.configure(state="disabled")

        def task():
            run_automation(entity, doc_numbers, self._log)
            self.root.after(0, lambda: self.start_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
