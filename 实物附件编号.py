"""
自动化填报工具 - Edge 浏览器版
依赖安装: pip install selenium
Edge WebDriver 由 selenium >= 4.6 自动管理，无需手动下载
"""
import pyautogui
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

ATTACH_TO_RUNNING_EDGE = True
DEBUGGER_ADDRESS = "127.0.0.1:9222"

TARGET_URL = "https://fssc.infore.com/hsae/account/voucher-print/list"

options = Options()
options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

from selenium.webdriver.edge.service import Service
service = Service(executable_path=r"C:\Users\lvpeng1\Desktop\自动化\msedgedriver.exe")
driver = webdriver.Edge(service=service, options=options)

driver.get(TARGET_URL)


# ---- XPath 配置 ----
XPATHS = {

    # ── 主体 ─────────────────────────────────────────────────────
    "主体选择框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[1]/span[2]/span/label/div[1]/i",
    "主体搜索框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[2]/div/div[2]/div[2]/div/div/div[1]/div[2]/div[1]/div[2]/span[2]/span/label/input",
    "主体搜索结果": "//span[normalize-space(text())='{value}']",

    # ── 日期 ─────────────────────────────────────────────────────
    "日期选择框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[2]/span[1]",

    # ── 单据编号 ─────────────────────────────────────────────────
    "单据编号输入框": "//*[@id='root']/div[2]/div[2]/div[2]/div[2]/div/div/div[2]/div[2]/div/div[3]/div/div/div[1]/div[2]/div[1]/div[4]/span[2]/span/label/input",

    # ── 结果表格 ─────────────────────────────────────────────────
    # 查询结果的表格行，取每行第二列（凭证号）
    # 如果提取不到，在 DevTools 里确认表格的 XPath 后修改
    "表格行": "//table//tbody//tr",

    # ── 可选 ─────────────────────────────────────────────────────
    "每次循环前点击的按钮": "",
}

# ---- 时间参数 ----
WAIT_TIMEOUT = 15
ACTION_DELAY = 0.8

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


def extract_voucher():
    """提取当前页面表格第二列（凭证号）的所有值"""
    try:
        time.sleep(2)  # 等表格加载
        rows = driver.find_elements(By.XPATH, XPATHS["表格行"])
        vouchers = []
        for row in rows:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 2:
                val = cells[1].text.strip()
                if val:
                    vouchers.append(val)
        return ", ".join(vouchers) if vouchers else "未找到"
    except Exception as e:
        return f"提取失败: {e}"


def show_results_popup(results, root):
    """在主线程弹出结果汇总窗口"""
    def _show():
        popup = tk.Toplevel(root)
        popup.title("凭证号汇总结果")
        popup.geometry("600x400")
        popup.resizable(True, True)

        # 表格
        tree = ttk.Treeview(
            popup,
            columns=("单据编号", "凭证号"),
            show="headings"
        )
        tree.heading("单据编号", text="单据编号")
        tree.heading("凭证号",   text="凭证号")
        tree.column("单据编号", width=220, anchor="center")
        tree.column("凭证号",   width=320, anchor="center")

        for doc_num, voucher in results.items():
            tree.insert("", tk.END, values=(doc_num, voucher))

        tree.pack(fill="both", expand=True, padx=10, pady=(10, 0))

        # 复制按钮
        def copy_all():
            text = "单据编号\t凭证号\n"
            for doc_num, voucher in results.items():
                text += f"{doc_num}\t{voucher}\n"
            popup.clipboard_clear()
            popup.clipboard_append(text)
            messagebox.showinfo("提示", "已复制到剪贴板", parent=popup)

        ttk.Button(popup, text="复制到剪贴板", command=copy_all).pack(pady=8)

    root.after(0, _show)


def run_automation(entity: str, doc_numbers: list, log, root):
        wait = WebDriverWait(driver, WAIT_TIMEOUT)
        actions = ActionChains(driver)

        success_count = 0
        fail_list = []
        results = {}  # 单据编号 → 凭证号

        for idx, doc_num in enumerate(doc_numbers):
            doc_num = doc_num.strip()
            if not doc_num:
                continue

            log(f"\n[{idx + 1}/{len(doc_numbers)}] 处理单据: {doc_num}")

            try:
                # ── 刷新页面 ──────────────────────────────────────
                driver.refresh()
                time.sleep(2)
                log("  → 已刷新页面")

                # ── Step 1：主体 ──────────────────────────────────
                log(f"  → 点击主体选择框")
                click_el(wait, XPATHS["主体选择框"])
                time.sleep(3)

                log(f"  → 在搜索框输入: {entity}")
                clear_and_type(wait, XPATHS["主体搜索框"], entity)
                time.sleep(1)
                ActionChains(driver).send_keys(Keys.RETURN).perform()
                time.sleep(1)

                result_xpath = XPATHS["主体搜索结果"].replace("{value}", entity)
                result_el = wait.until(
                    EC.element_to_be_clickable((By.XPATH, result_xpath))
                )
                time.sleep(2)
                actions.double_click(result_el).perform()
                log(f"  → 已双击选中主体: {entity}")
                time.sleep(4)

                # ── Step 2：日期 ──────────────────────────────────
                log(f"  → 点击日期选择框，输入日期")
                el = wait.until(EC.element_to_be_clickable((By.XPATH, XPATHS["日期选择框"])))
                el.click()
                time.sleep(1)
                ActionChains(driver).send_keys("2026-01-01").perform()
                ActionChains(driver).send_keys(Keys.RETURN).perform()
                ActionChains(driver).send_keys(Keys.RETURN).perform()
                time.sleep(2)

                # ── Step 3：单据编号 ──────────────────────────────
                log(f"  → 输入单据编号: {doc_num}")
                doc_inp = clear_and_type(wait, XPATHS["单据编号输入框"], doc_num, delay=0.3)
                doc_inp.send_keys(Keys.RETURN)
                time.sleep(2)

                # ── Step 4：提取凭证号 ────────────────────────────
                log(f"  → 提取凭证号")
                voucher = extract_voucher()
                results[doc_num] = voucher
                log(f"  → 凭证号: {voucher}")

                log(f"  ✓ 完成")
                success_count += 1

            except Exception as e:
                log(f"  ✗ 失败: {e}")
                results[doc_num] = "失败"
                fail_list.append(doc_num)

        # ── 汇总 ─────────────────────────────────────────────────
        log(f"\n{'=' * 40}")
        log(f"完成: {success_count} 条成功")
        if fail_list:
            log(f"失败 {len(fail_list)} 条: {', '.join(fail_list)}")
        else:
            log("全部处理成功！")

        # ── 弹出结果窗口 ──────────────────────────────────────────
        show_results_popup(results, root)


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
        f.rowconfigure(4, weight=1)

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

        self._clear_log()
        self._log(f"主体: {entity}  单据数量: {len(doc_numbers)}")
        self.start_btn.configure(state="disabled")

        def task():
            run_automation(entity, doc_numbers, self._log, self.root)
            self.root.after(0, lambda: self.start_btn.configure(state="normal"))

        threading.Thread(target=task, daemon=True).start()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
