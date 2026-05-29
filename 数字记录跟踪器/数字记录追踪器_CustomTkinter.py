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

# ── 北欧冷调风：固定浅色模式 ──────────────────────
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")

CONFIG_FILE = os.path.join(os.path.expanduser("~"), ".number_tracker_config.json")
DEFAULT_FILENAME = "数字记录.xlsx"
DEFAULT_FILE = os.path.join(os.path.expanduser("~"), "Desktop", DEFAULT_FILENAME)

# ── 色板 ────────────────────────────────────────────
C_BG        = "#F2F4F7"   # 窗口底色
C_SURFACE   = "#EAECF0"   # 顶栏 / 底栏 / 表头
C_BORDER    = "#D4D9E3"   # 边框
C_TEXT      = "#3A4458"   # 主文字
C_MUTED     = "#8A95A8"   # 次要文字
C_ACCENT    = "#5B7FA6"   # 主色（仅添加按钮）
C_ACCENT_HV = "#4A6E94"   # 主色 hover
C_ROW_WARN  = "#F7F4EC"   # 预警行底色
C_ROW_OVD   = "#F5EEED"   # 超期行底色
C_TEXT_WARN = "#B89A5A"   # 预警文字
C_TEXT_OVD  = "#A05A54"   # 超期文字
C_SEL       = "#DDE4EE"   # 选中行

FONT_NORMAL = ("PingFang SC", 13)
FONT_BOLD   = ("PingFang SC", 12, "bold")
FONT_SMALL  = ("PingFang SC", 11)
FONT_LABEL  = ("PingFang SC", 11)


class NumberTrackerApp:
    def __init__(self, root: ctk.CTk):
        self.root = root
        self.root.title("数字记录跟踪器")
        self.root.geometry("880x580")
        self.root.minsize(640, 420)
        self.root.configure(fg_color=C_BG)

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
        top = ctk.CTkFrame(self.root, fg_color=C_SURFACE, corner_radius=0)
        top.pack(fill="x")

        inner_top = ctk.CTkFrame(top, fg_color="transparent")
        inner_top.pack(fill="x", padx=24, pady=12)

        ctk.CTkLabel(inner_top, text="数字串",
                     font=ctk.CTkFont(family="PingFang SC", size=11, weight="bold"),
                     text_color=C_MUTED).pack(side="left")

        self.entry_var = tk.StringVar()
        entry = ctk.CTkEntry(inner_top, textvariable=self.entry_var, width=220,
                             font=ctk.CTkFont(family="PingFang SC", size=13),
                             fg_color="#FFFFFF", border_color=C_BORDER,
                             text_color=C_TEXT, placeholder_text="在此输入…",
                             placeholder_text_color=C_MUTED, corner_radius=7)
        entry.pack(side="left", padx=(10, 12))
        entry.bind("<Return>", lambda _: self.add_record())

        # 添加：主色实心按钮
        self._solid_btn(inner_top, "添加", self.add_record).pack(side="left", padx=(0, 6))
        # 其余：幽灵按钮
        self._ghost_btn(inner_top, "刷新",     self.load_and_refresh).pack(side="left", padx=3)
        self._ghost_btn(inner_top, "打开文件", self.open_file).pack(side="left", padx=3)
        self._ghost_btn(inner_top, "选择文件夹", self.choose_folder).pack(side="right", padx=3)

        # ▸ 表格区
        table_wrap = tk.Frame(self.root, bg=C_BG)
        table_wrap.pack(fill="both", expand=True, padx=0, pady=0)

        self._setup_table_style()

        cols = ("序号", "数字串", "输入时间", "距录入天数", "备注")
        self.tree = ttk.Treeview(table_wrap, columns=cols, show="headings",
                                 selectmode="extended", style="Nordic.Treeview")

        widths = {"序号": 55, "数字串": 210, "输入时间": 170, "距录入天数": 100, "备注": 240}
        for col in cols:
            self.tree.heading(col, text=col.upper(),
                              command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=widths[col], anchor="center")

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.tag_configure("overdue", background=C_ROW_OVD,  foreground=C_TEXT_OVD)
        self.tree.tag_configure("warning", background=C_ROW_WARN, foreground=C_TEXT_WARN)
        self.tree.tag_configure("normal",  background="#FFFFFF",   foreground=C_TEXT)

        # ▸ 底部栏
        bot_bar = ctk.CTkFrame(self.root, fg_color=C_SURFACE, corner_radius=0)
        bot_bar.pack(fill="x", side="bottom")

        inner_bot = ctk.CTkFrame(bot_bar, fg_color="transparent")
        inner_bot.pack(fill="x", padx=24, pady=10)

        self._delete_btn(inner_bot, "删除选中", self.delete_record).pack(side="left")

        self.status_var = tk.StringVar()
        self.status_label = tk.Label(
            inner_bot, textvariable=self.status_var,
            anchor="e", bg=C_SURFACE, fg=C_MUTED,
            font=FONT_SMALL
        )
        self.status_label.pack(side="right")

        self._update_status()

    def _solid_btn(self, parent, text, cmd):
        """主色实心按钮（仅用于添加）"""
        return ctk.CTkButton(
            parent, text=text, command=cmd,
            fg_color=C_ACCENT, hover_color=C_ACCENT_HV,
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="PingFang SC", size=13, weight="bold"),
            width=72, height=32, corner_radius=7
        )

    def _ghost_btn(self, parent, text, cmd):
        """幽灵按钮（描边，无填充）"""
        return ctk.CTkButton(
            parent, text=text, command=cmd,
            fg_color="transparent", hover_color="#ECEEF3",
            border_width=1, border_color=C_BORDER,
            text_color=C_MUTED,
            font=ctk.CTkFont(family="PingFang SC", size=12),
            width=80, height=32, corner_radius=7
        )

    def _delete_btn(self, parent, text, cmd):
        """删除按钮：红色描边幽灵"""
        return ctk.CTkButton(
            parent, text=text, command=cmd,
            fg_color="transparent", hover_color="#F5EEED",
            border_width=1, border_color="#CDB8B6",
            text_color=C_TEXT_OVD,
            font=ctk.CTkFont(family="PingFang SC", size=12),
            width=88, height=30, corner_radius=7
        )

    def _setup_table_style(self):
        style = ttk.Style()
        style.configure("Nordic.Treeview",
                        font=FONT_NORMAL, rowheight=34,
                        background="#FFFFFF", fieldbackground="#FFFFFF",
                        borderwidth=0, relief="flat")
        style.configure("Nordic.Treeview.Heading",
                        font=FONT_BOLD,
                        background=C_SURFACE, foreground=C_MUTED,
                        relief="flat", borderwidth=0)
        style.map("Nordic.Treeview",
                  background=[("selected", C_SEL)],
                  foreground=[("selected", C_TEXT)])
        style.layout("Nordic.Treeview", [
            ("Nordic.Treeview.treearea", {"sticky": "nswe"})
        ])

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
            f"共 {len(self.records)} 条记录   ·   超期 {overdue} 条   ·   {os.path.abspath(self.data_file)}"
        )

    def _show_sync_ok(self):
        self.status_var.set(f"✓ 已同步   {os.path.abspath(self.data_file)}")
        self.status_label.configure(bg=C_SURFACE, fg="#5A9470")
        if self._sync_timer:
            self.root.after_cancel(self._sync_timer)
        self._sync_timer = self.root.after(2000, self._restore_status)

    def _restore_status(self):
        self.status_label.configure(bg=C_SURFACE, fg=C_MUTED)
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
