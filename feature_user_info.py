"""功能五：按关键词采集抖音用户信息。来源：获取主页信息_gui.py"""
import csv
import threading
import time
from tkinter import BOTH, DISABLED, LEFT, NORMAL, W, X, StringVar
from tkinter import ttk, messagebox

from DrissionPage import ChromiumPage

from common import COLORS, FONTS, make_card, output_path, LogPanel


class UserInfoPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.key_var = StringVar()
        self.page_var = StringVar(value="1")
        self.is_running = False
        self.crawl_thread = None
        self.dp = None
        self._build_ui()

    def _build_ui(self):
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=16, pady=12)

        title = ttk.Label(container, text="按关键词采集用户信息",
                          style="Primary.TLabel", font=FONTS["title"])
        title.pack(anchor=W, pady=(0, 10))

        setting_card = make_card(container, "搜索设置")
        setting_card.pack(fill=X, pady=(0, 10))

        grid = ttk.Frame(setting_card, style="Card.TFrame")
        grid.pack(fill=X, padx=14, pady=10)

        ttk.Label(grid, text="用户名/关键词：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 8), pady=8)
        self.key_entry = ttk.Entry(grid, textvariable=self.key_var, style="Modern.TEntry", width=36)
        self.key_entry.grid(row=0, column=1, sticky=W, pady=8)

        ttk.Label(grid, text="爬取页数：", style="Primary.TLabel").grid(
            row=0, column=2, sticky=W, padx=(18, 8), pady=8)
        self.page_entry = ttk.Entry(grid, textvariable=self.page_var, style="Modern.TEntry", width=10)
        self.page_entry.grid(row=0, column=3, sticky=W, pady=8)

        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.pack(fill=X, pady=(0, 10))

        # 日志面板先创建对象（供清空按钮引用），稍后统一 pack 到正确位置
        self.log_panel = LogPanel(container, "爬取日志")

        self.start_btn = ttk.Button(btn_frame, text="开始爬取",
                                    command=self.start_crawl,
                                    style="Primary.TButton", width=14)
        self.start_btn.pack(side=LEFT, padx=(0, 8), pady=6)

        self.stop_btn = ttk.Button(btn_frame, text="停止爬取",
                                   command=self.stop_crawl,
                                   style="Warning.TButton", width=14, state=DISABLED)
        self.stop_btn.pack(side=LEFT, padx=(0, 8), pady=6)

        self.clear_btn = ttk.Button(btn_frame, text="清空日志",
                                    command=self.log_panel.clear,
                                    style="Secondary.TButton", width=14)
        self.clear_btn.pack(side=LEFT, pady=6)

        self.progress = ttk.Progressbar(container, orient="horizontal",
                                        mode='indeterminate', length=600)
        self.progress.pack(fill=X, pady=(0, 10))

        self.log_panel.pack(fill=BOTH, expand=True)

        self.log_panel.log("欢迎使用「按关键词采集用户信息」！")
        self.log_panel.log("输入用户名/关键词与页数后点击「开始爬取」。")

    def start_crawl(self):
        key = self.key_var.get().strip()
        page_str = self.page_var.get().strip()

        if not key:
            messagebox.showerror("错误", "请输入要爬取的用户名/关键词！")
            return
        try:
            page = int(page_str)
            if page <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("错误", "请输入有效的正整数页数！")
            return

        self.is_running = True
        self.start_btn.config(state=DISABLED)
        self.stop_btn.config(state=NORMAL)
        self.progress.start()

        self.crawl_thread = threading.Thread(target=self.crawl_data, args=(key, page), daemon=True)
        self.crawl_thread.start()

    def stop_crawl(self):
        self.is_running = False
        self.stop_btn.config(state=DISABLED)
        self.progress.stop()
        self.log_panel.log("用户手动停止爬取", "warning")

    def crawl_data(self, key, page):
        try:
            csv_file = output_path(f'douyin_users_{key}.csv')
            self.log_panel.log(f"初始化CSV文件：{csv_file}")

            with open(csv_file, 'w', newline='', encoding='utf-8-sig') as f:
                csv.writer(f).writerow(['抖音昵称', '个人简介', '账号概览'])

            self.log_panel.log("启动浏览器...")
            self.dp = ChromiumPage()
            self.dp.get(f'https://www.douyin.com/jingxuan/search/{key}?type=user')
            self.log_panel.log("页面加载完成，开始滚动加载内容...")

            for i in range(page):
                if not self.is_running:
                    break
                self.dp.scroll.to_bottom()
                self.log_panel.log(f"滚动加载第 {i + 1}/{page} 页")
                time.sleep(1)

            if not self.is_running:
                return

            self.log_panel.log("等待用户卡片加载...")
            self.dp.wait.eles_loaded('css:li.SwZLHMKk.NNskZiB_', timeout=10)

            lis = self.dp.eles('css:li.SwZLHMKk.NNskZiB_')
            self.log_panel.log(f"共找到 {len(lis)} 个用户")

            count = 0
            with open(csv_file, 'a', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                for li in lis:
                    if not self.is_running:
                        break
                    try:
                        nickname = li.ele('css:p.v9LWb7QE').text
                    except Exception:
                        nickname = ""
                    try:
                        jianjie = li.ele('css:p.Kdb5Km3i').text
                    except Exception:
                        jianjie = ""
                    try:
                        dagai = li.ele('css:div.jjebLXt0').text
                    except Exception:
                        dagai = ""

                    writer.writerow([nickname, jianjie, dagai])
                    count += 1
                    self.log_panel.log(f"已爬取 {count}/{len(lis)} | 昵称：{nickname}")

            self.log_panel.log(f"爬取完成！共获取 {count} 条用户数据", "success")
            self.log_panel.log(f"数据已保存至：{csv_file}")
            self.after(0, lambda: messagebox.showinfo(
                "成功", f"爬取完成！\n共获取 {count} 条用户数据\n文件保存至：{csv_file}"))

        except Exception as e:
            self.log_panel.log(f"爬取出错：{str(e)}", "error")
            self.after(0, lambda: messagebox.showerror("错误", f"爬取过程中发生错误：{str(e)}"))

        finally:
            self.is_running = False
            self.after(0, lambda: self.start_btn.config(state=NORMAL))
            self.after(0, lambda: self.stop_btn.config(state=DISABLED))
            self.after(0, self.progress.stop)

    def on_close(self):
        """退出前清理（确认提示由主窗口统一处理）。"""
        self.is_running = False
        self.progress.stop()
