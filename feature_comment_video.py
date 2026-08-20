"""功能三：按视频链接采集单个视频的评论。来源：抖音评论_基础版.py（由命令行版改为 GUI）"""
import csv
import threading
import time
from datetime import datetime
from tkinter import BOTH, DISABLED, LEFT, NORMAL, W, X
from tkinter import ttk, messagebox

import pyautogui
from DrissionPage import ChromiumPage

from common import COLORS, FONTS, make_card, output_path, CoordinateCapture, LogPanel


class CommentVideoPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.driver = None
        self.is_running = False
        self._build_ui()

    def _build_ui(self):
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=16, pady=12)

        title = ttk.Label(container, text="按视频链接采集评论",
                          style="Primary.TLabel", font=FONTS["title"])
        title.pack(anchor=W, pady=(0, 10))

        # 参数卡片
        setting_card = make_card(container, "视频设置")
        setting_card.pack(fill=X, pady=(0, 10))

        grid = ttk.Frame(setting_card, style="Card.TFrame")
        grid.pack(fill=X, padx=14, pady=10)

        ttk.Label(grid, text="视频链接：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 8), pady=8)
        self.url_entry = ttk.Entry(grid, style="Modern.TEntry", width=48)
        self.url_entry.grid(row=0, column=1, columnspan=3, sticky=W, pady=8)

        ttk.Label(grid, text="文件名：", style="Primary.TLabel").grid(
            row=1, column=0, sticky=W, padx=(0, 8), pady=8)
        self.name_entry = ttk.Entry(grid, style="Modern.TEntry", width=24)
        self.name_entry.insert(0, "单视频评论")
        self.name_entry.grid(row=1, column=1, sticky=W, pady=8)

        ttk.Label(grid, text="滚动次数：", style="Primary.TLabel").grid(
            row=1, column=2, sticky=W, padx=(18, 8), pady=8)
        self.page_entry = ttk.Entry(grid, style="Modern.TEntry", width=12)
        self.page_entry.insert(0, "5")
        self.page_entry.grid(row=1, column=3, sticky=W, pady=8)

        # 坐标卡片
        coord_card = make_card(container, "滚动坐标设置")
        coord_card.pack(fill=X, pady=(0, 10))

        coord_grid = ttk.Frame(coord_card, style="Card.TFrame")
        coord_grid.pack(fill=X, padx=14, pady=8)
        self.coord = CoordinateCapture(coord_grid)
        self.coord.grid(row=0, column=0, sticky=W)

        # 按钮
        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.pack(fill=X, pady=(0, 10))

        self.start_btn = ttk.Button(btn_frame, text="开始采集",
                                    command=self.start_collect,
                                    style="Primary.TButton", width=16)
        self.start_btn.pack(side=LEFT, padx=(0, 10), pady=6)

        self.stop_btn = ttk.Button(btn_frame, text="停止采集",
                                   command=self.stop_collect,
                                   style="Warning.TButton", width=16, state=DISABLED)
        self.stop_btn.pack(side=LEFT, pady=6)

        # 日志
        self.log_panel = LogPanel(container, "运行日志")
        self.log_panel.pack(fill=BOTH, expand=True)

        self.log_panel.log("欢迎使用「按视频链接采集评论」！")
        self.log_panel.log("输入视频链接、文件名与滚动次数后点击「开始采集」。")

    def start_collect(self):
        url = self.url_entry.get().strip()
        name = self.name_entry.get().strip()
        if not url:
            messagebox.showerror("输入错误", "请输入视频链接！")
            return
        if not name:
            messagebox.showerror("输入错误", "请输入文件名！")
            return
        try:
            page = int(self.page_entry.get())
            if page <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("输入错误", "滚动次数必须为正整数！")
            return

        self.start_btn.config(state=DISABLED)
        self.stop_btn.config(state=NORMAL)
        self.is_running = True

        threading.Thread(target=self.collect_main, args=(url, name, page), daemon=True).start()

    def stop_collect(self):
        self.is_running = False
        self.log_panel.log("正在停止采集...", "warning")
        self.stop_btn.config(state=DISABLED)

    def collect_main(self, url, name, page):
        try:
            if self.driver is None:
                self.log_panel.log("正在初始化浏览器...")
                self.driver = ChromiumPage()
                self.driver.listen.start(
                    'https://www.douyin.com/aweme/v1/web/comment/list/', method='GET')

            self.log_panel.log("打开页面...")
            self.driver.get(url)
            time.sleep(1)

            all_comments = []
            for i in range(page):
                if not self.is_running:
                    break
                self.log_panel.log(f"评论滚动中... {i + 1}/{page}")
                x = self.coord.get_x()
                y = self.coord.get_y()
                pyautogui.moveTo(x, y, duration=1)
                pyautogui.scroll(-2000)
                time.sleep(1.5)

                resp = self.driver.listen.wait(timeout=3)
                if resp:
                    data = resp.response.body
                    if isinstance(data, dict) and 'comments' in data:
                        all_comments.append(data)

            if not all_comments:
                self.log_panel.log("未获取到任何评论", "warning")
                return

            csv_filename = output_path(f'抖音评论_提取结果_{name}.csv')
            csv_headers = ['评论内容(text)', '用户名(nickname)', 'IP属地(ip_label)',
                           '时间', '用户抖音号(uid)', '点赞']

            with open(csv_filename, 'a', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=csv_headers)
                writer.writeheader()
                total = 0
                for batch in all_comments:
                    for comment in batch['comments']:
                        create_time = comment.get('create_time', 0)
                        local_time = (datetime.fromtimestamp(create_time)
                                      if create_time else '未知')
                        writer.writerow({
                            '评论内容(text)': comment.get('text', '未知'),
                            '用户名(nickname)': comment.get('user', {}).get('nickname', '未知'),
                            'IP属地(ip_label)': comment.get('ip_label', '未知'),
                            '时间': local_time,
                            '用户抖音号(uid)': comment.get('user', {}).get('short_id', '未知'),
                            '点赞': comment.get('digg_count', '未知'),
                        })
                        total += 1

            self.log_panel.log(f"已提取目标字段到 {csv_filename}，共 {total} 条", "success")
        except Exception as e:
            self.log_panel.log(f"采集过程出错：{str(e)}", "error")
            self.after(0, lambda: messagebox.showerror("错误", f"采集过程出错：{str(e)}"))
        finally:
            self.is_running = False
            self.after(0, lambda: self.start_btn.config(state=NORMAL))
            self.after(0, lambda: self.stop_btn.config(state=DISABLED))

    def on_close(self):
        """退出前清理（确认提示由主窗口统一处理）。"""
        self.is_running = False
        self.coord.stop()
