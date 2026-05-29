#!/opt/anaconda3/bin/python3
import customtkinter as ctk
from tkinter import ttk, messagebox, filedialog
import tkinter as tk
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
import os
import json
import subprocess
import sys
from datetime import datetime

# ── 跟随系统深色/浅色模式 ──────────────────────────
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".number_tracker_config.json")
DEFAULT_FILENAME = "数字记录.xlsx"
DEFAULT_FILE = os.path.join(os.path.expanduser("~"), "Desktop", DEFAULT_FILENAME)

FONT_NORMAL = ("PingFang SC", 13)
FONT_BOLD   = ("PingFang SC", 13, "bold")
FONT_SMALL  = ("PingFang SC", 11)


class NumberTrackerApp:
    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("数字记录追踪器")
        self.root.geometry("880x580")
        self.root.minsize(640, 420)

        self.records: list[dict] = []
        self.data_file = DEFAULT_FILE
        self._sync_timer = None

        self.load_config()
        self.setup_ui()
        self.load_and_refresh()

    # ── 配置 ─────────────────────────────────────────

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    self.data_file = json.load(f).get("data_file", DEFAULT_FILE)
            except Exception:
                pass

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"data_file": self.data_file}, f, ensure_ascii=False)
        except Exception:
            pass

    # ── 界面 ─────────────────────────────────────────

    def setup_ui(self):
        # ▸ 顶部输入区
        top = ctk.CTkFrame(self.root, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(14, 6))

        ctk.CTkLabel(top, text="输入数字串：", font=ctk.CTkFont(size=13)).pack(side="left")

        self.entry_var = tk.StringVar()
        entry = ctk.CTkEntry(top, textvariable=self.entry_var, width=210,
                             font=ctk.CTkFont(size=13), placeholder_text="在此输入…")
        entry.pack(side="left", padx=8)
        entry.bind("<Return>", lambda _: self.add_record())

        self._btn(top, "添加记录",  self.add_record,       "#4CAF50", "#388E3C").pack(side="left", padx=3)
        self._btn(top, "刷新",      self.load_and_refresh, "#2196F3", "#1565C0").pack(side="left", padx=3)
        self._btn(top, "打开文件",  self.open_file,        "#FF9800", "#E65100").pack(side="left", padx=3)
        self._btn(top, "选择文件夹", self.choose_folder,   "#9C27B0", "#6A1B9A").pack(side="right", padx=3)

        # ▸ 表格区
        table_wrap = tk.Frame(self.root, bg="#2b2b2b" if self._is_dark() else "#f0f0f0")
        table_wrap.pack(fill="both", expand=True, padx=16, pady=4)

        self._setup_table_style()

        cols = ("序号", "数字串", "输入时间", "距录入天数", "备注")
        self.tree = ttk.Treeview(table_wrap, columns=cols, show="headings",
                                 selectmode="extended", style="Custom.Treeview")

        widths = {"序号": 55, "数字串": 200, "输入时间": 165, "距录入天数": 95, "备注": 240}
        for col in cols:
            self.tree.heading(col, text=col, command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=widths[col], anchor="center")

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.tag_configure("overdue", background="#ffcccc", foreground="#c62828")
        self.tree.tag_configure("warning", background="#fff9c4", foreground="#b35f00")
        self.tree.tag_configure("normal",  background="white",   foreground="#212121")

        # ▸ 底部按钮
        bot = ctk.CTkFrame(self.root, fg_color="transparent")
        bot.pack(fill="x", padx=16, pady=(4, 10))
        self._btn(bot, "删除选中记录", self.delete_record, "#f44336", "#b71c1c").pack(side="left", padx=3)

        # ▸ 状态栏
        self.status_var = tk.StringVar()
        self.status_label = tk.Label(
            self.root, textvariable=self.status_var,
            anchor="w", bg="#d0d0d0", fg="#444",
            font=FONT_SMALL, pady=5, padx=12
        )
        self.status_label.pack(fill="x", side="bottom")
        self._update_status()

    def _btn(self, parent, text, cmd, color, hover):
        return ctk.CTkButton(
            parent, text=text, command=cmd,
            fg_color=color, hover_color=hover,
            font=ctk.CTkFont(size=13), width=90, height=32,
            corner_radius=6
        )

    def _setup_table_style(self):
        style = ttk.Style()
        style.configure("Custom.Treeview",
                        font=FONT_NORMAL, rowheight=30, borderwidth=0)
        style.configure("Custom.Treeview.Heading",
                        font=FONT_BOLD)
        style.map("Custom.Treeview",
                  background=[("selected", "#bbdefb")],
                  foreground=[("selected", "#0d47a1")])

    def _is_dark(self):
        return ctk.get_appearance_mode().lower() == "dark"

    # ── 数据 ─────────────────────────────────────────

    def load_records(self):
        self.records = []
        if not os.path.exists(self.data_file):
            return
        try:
            wb = openpyxl.load_workbook(self.data_file)
            ws = wb.active
            for row in ws.iter_rows(min_row=2, values_only=True):
                nums  = str(row[0]).strip() if row[0] is not None else ""
                time_ = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
                note  = str(row[2]).strip() if len(row) > 2 and row[2] is not None else ""
                if not nums and not time_:
                    continue
                self.records.append({"数字串": nums, "输入时间": time_, "备注": note})
        except Exception as e:
            messagebox.showerror("读取失败", f"无法读取文件：\n{e}")

    def save_records(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.data_file)), exist_ok=True)
        HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
        RED_FILL = PatternFill("solid", fgColor="FFCCCC")
        YEL_FILL = PatternFill("solid", fgColor="FFF9C4")
        CENTER   = Alignment(horizontal="center")

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "数字记录"
        ws.append(["数字串", "输入时间", "备注", "距录入天数"])
        for cell in ws[1]:
            cell.fill = HDR_FILL
            cell.font = Font(bold=True)
            cell.alignment = CENTER
        ws.column_dimensions["A"].width = 28
        ws.column_dimensions["B"].width = 22
        ws.column_dimensions["C"].width = 25
        ws.column_dimensions["D"].width = 14

        now = datetime.now()
        for rec in self.records:
            try:
                t    = datetime.strptime(rec["输入时间"], "%Y-%m-%d %H:%M:%S")
                days = (now - t).days
                days_str = f"{days} 天"
            except Exception:
                days, days_str = 0, "?"
            ws.append([rec.get("数字串", ""), rec.get("输入时间", ""),
                       rec.get("备注", ""), days_str])
            row_i = ws.max_row
            fill  = RED_FILL if days >= 7 else (YEL_FILL if days >= 5 else None)
            for cell in ws[row_i]:
                cell.alignment = CENTER
                if fill:
                    cell.fill = fill

        try:
            wb.save(self.data_file)
            self._show_sync_ok()
        except PermissionError:
            messagebox.showerror("保存失败",
                "文件无法写入：\n① 文件正被 Excel 打开，请关闭后重试\n② 文件夹无写入权限\n\n"
                f"路径：{self.data_file}")
        except Exception as e:
            messagebox.showerror("保存失败", f"{type(e).__name__}: {e}\n路径：{self.data_file}")

    # ── 表格 ─────────────────────────────────────────

    def refresh_table(self):
        self.tree.delete(*self.tree.get_children())
        now = datetime.now()
        for i, rec in enumerate(self.records):
            try:
                t = datetime.strptime(rec["输入时间"], "%Y-%m-%d %H:%M:%S")
                days = (now - t).days
                days_str = f"{days} 天"
                tag = "overdue" if days >= 7 else ("warning" if days >= 5 else "normal")
            except Exception:
                days_str, tag = "?", "normal"

            self.tree.insert("", "end", iid=str(i), tags=(tag,),
                             values=(i + 1, rec.get("数字串", ""),
                                     rec.get("输入时间", ""), days_str,
                                     rec.get("备注", "")))
        self._update_status()

    def load_and_refresh(self):
        self.load_records()
        self.refresh_table()

    def _update_status(self):
        overdue = sum(1 for r in self.records if self._days_since(r.get("输入时间", "")) >= 7)
        self.status_var.set(
            f"  文件：{os.path.abspath(self.data_file)}"
            f"   |   共 {len(self.records)} 条"
            f"   |   超期（≥7天）：{overdue} 条"
        )

    def _show_sync_ok(self):
        self.status_var.set(f"  ✓ 已同步到：{os.path.abspath(self.data_file)}")
        self.status_label.configure(bg="#a5d6a7", fg="#1b5e20")
        if self._sync_timer:
            self.root.after_cancel(self._sync_timer)
        self._sync_timer = self.root.after(2000, self._restore_status)

    def _restore_status(self):
        self.status_label.configure(bg="#d0d0d0", fg="#444")
        self._update_status()

    def _days_since(self, time_str):
        try:
            return (datetime.now() - datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")).days
        except Exception:
            return 0

    # ── 操作 ─────────────────────────────────────────

    def add_record(self):
        text = self.entry_var.get().strip()
        if not text:
            messagebox.showwarning("提示", "请输入数字串后再添加")
            return
        self.records.append({
            "数字串": text,
            "输入时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "备注": ""
        })
        self.save_records()
        self.entry_var.set("")
        self.refresh_table()

    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先点击选中要删除的记录")
            return
        if messagebox.askyesno("确认删除", f"确定要删除选中的 {len(selected)} 条记录吗？"):
            for iid in sorted(selected, key=int, reverse=True):
                self.records.pop(int(iid))
            self.save_records()
            self.refresh_table()

    def choose_folder(self):
        folder = filedialog.askdirectory(title="选择数据文件保存位置")
        if folder:
            self.data_file = os.path.join(folder, DEFAULT_FILENAME)
            self.save_config()
            self.load_and_refresh()
            messagebox.showinfo("设置成功", f"数据文件已切换到：\n{self.data_file}")

    def open_file(self):
        if not os.path.exists(self.data_file):
            messagebox.showwarning("提示", "数据文件尚不存在，请先添加一条记录")
            return
        try:
            if sys.platform == "win32":
                os.startfile(self.data_file)
            else:
                subprocess.call(["open", self.data_file])
        except Exception as e:
            messagebox.showerror("打开失败", str(e))

    def _sort_by(self, col):
        key_map = {
            "序号":    lambda r: int(r.get("序号", 0)),
            "数字串":  lambda r: r.get("数字串", ""),
            "输入时间": lambda r: r.get("输入时间", ""),
            "距录入天数": lambda r: self._days_since(r.get("输入时间", "")),
            "备注":    lambda r: r.get("备注", ""),
        }
        if col in key_map:
            self.records.sort(key=key_map[col], reverse=True)
            self.refresh_table()


def main():
    root = ctk.CTk()
    NumberTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
