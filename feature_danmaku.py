"""功能二：按直播链接采集实时弹幕。来源：弹幕抓取_界面.py"""
import csv
import threading
import time
from tkinter import (BOTH, DISABLED, END, LEFT, NORMAL, W, X, StringVar)
from tkinter import ttk, messagebox

from DrissionPage import ChromiumPage

from common import COLORS, FONTS, make_card, output_path, LogPanel


class DanmakuPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.live_url = StringVar()
        self.captured_danmaku = set()
        self.csv_file_path = ''
        self.is_running = False
        self.dp = None
        self.collect_thread = None
        self._build_ui()

    def _build_ui(self):
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=16, pady=12)

        title = ttk.Label(container, text="按直播链接采集弹幕",
                          style="Primary.TLabel", font=FONTS["title"])
        title.pack(anchor=W, pady=(0, 10))

        # 链接输入卡片
        url_card = make_card(container, "直播设置")
        url_card.pack(fill=X, pady=(0, 10))

        grid = ttk.Frame(url_card, style="Card.TFrame")
        grid.pack(fill=X, padx=14, pady=10)

        ttk.Label(grid, text="直播链接：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 8), pady=8)
        ttk.Entry(grid, textvariable=self.live_url, style="Modern.TEntry", width=52).grid(
            row=0, column=1, sticky=W, pady=8)
        self.live_url.set("https://live.douyin.com/444241438327")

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

        # 实时弹幕展示 + 日志
        show_card = make_card(container, "实时弹幕展示")
        show_card.pack(fill=BOTH, expand=True, pady=(0, 10))

        self.danmaku_text = LogPanel(show_card, "弹幕内容")
        self.danmaku_text.pack(fill=BOTH, expand=True, padx=12, pady=10)

        self.log_panel = LogPanel(container, "运行日志")
        self.log_panel.pack(fill=BOTH, expand=True)

        self.log_panel.log("欢迎使用「按直播链接采集弹幕」！")
        self.log_panel.log("输入直播间链接后点击「开始采集」。")

    def init_csv(self):
        try:
            with open(self.csv_file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=['弹幕内容', '抓取时间'])
                writer.writeheader()
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("错误", f"初始化CSV文件失败：{e}"))
            raise

    def write_danmaku_to_csv(self, danmu_text):
        try:
            with open(self.csv_file_path, 'a', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=['弹幕内容', '抓取时间'])
                writer.writerow({'弹幕内容': danmu_text,
                                 '抓取时间': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())})
        except Exception as e:
            self.append_danmaku(f"【错误】写入CSV失败：{e}")

    def append_danmaku(self, content):
        self.danmaku_text.log(content, "info")

    def _collect_core(self):
        try:
            self.dp = ChromiumPage()
            self.dp.get(self.live_url.get())
            self.append_danmaku("【提示】浏览器已启动，正在进入直播房间...")
        except Exception as e:
            self.append_danmaku(f"【错误】进入直播房间失败：{e}")
            self.is_running = False
            return

        self.init_csv()
        self.append_danmaku(f"【提示】CSV文件已初始化，保存路径：{self.csv_file_path}")
        self.append_danmaku("【提示】开始抓取弹幕，按「停止采集」结束...")

        while self.is_running:
            try:
                danmu_items = self.dp.eles(
                    'css:div[class*="chatroom"] span[class*="content"]', timeout=10)
                for item in danmu_items:
                    if not self.is_running:
                        break
                    try:
                        danmu_text = item.text.strip()
                        if danmu_text and danmu_text not in self.captured_danmaku:
                            self.captured_danmaku.add(danmu_text)
                            self.append_danmaku(f"弹幕：{danmu_text}")
                            self.write_danmaku_to_csv(danmu_text)
                    except Exception:
                        continue
                time.sleep(0.5)
            except Exception as e:
                self.append_danmaku(f"【错误】采集过程中出现异常：{e}")
                time.sleep(1)

        self._cleanup()

    def _cleanup(self):
        if self.dp:
            self.dp = None
        self.append_danmaku(f"\n【提示】采集停止，共获取 {len(self.captured_danmaku)} 条不重复弹幕")
        self.append_danmaku(f"【提示】弹幕已保存至：{self.csv_file_path}")
        self.append_danmaku("【提示】浏览器已关闭，程序就绪\n")

    def start_collect(self):
        if self.is_running:
            messagebox.showinfo("提示", "已在采集弹幕中，请勿重复点击！")
            return

        live_url = self.live_url.get().strip()
        if not live_url or not live_url.startswith("https://live.douyin.com/"):
            messagebox.warning("警告", "请输入有效的抖音直播链接！")
            return

        current_run_time = time.strftime('%Y%m%d_%H%M%S', time.localtime())
        self.csv_file_path = output_path(f'douyin_live_danmaku_{current_run_time}.csv')

        self.is_running = True
        self.captured_danmaku.clear()
        self.danmaku_text.clear()

        self.start_btn.config(state=DISABLED)
        self.stop_btn.config(state=NORMAL)

        self.collect_thread = threading.Thread(target=self._collect_core, daemon=True)
        self.collect_thread.start()

    def stop_collect(self):
        if not self.is_running:
            messagebox.showinfo("提示", "未在采集弹幕中，无需停止！")
            return
        self.is_running = False
        if self.collect_thread and self.collect_thread.is_alive():
            self.collect_thread.join(timeout=5)
        self.start_btn.config(state=NORMAL)
        self.stop_btn.config(state=DISABLED)

    def on_close(self):
        """退出前清理（确认提示由主窗口统一处理）。"""
        self.is_running = False
