"""功能一：按关键词搜索视频，逐个抓取评论。来源：采集评论_关键词.py"""
import csv
import threading
import time
from datetime import datetime
from tkinter import (BOTH, DISABLED, END, LEFT, NORMAL, W, X, Y, StringVar)
from tkinter import ttk, messagebox

import pyautogui
from DrissionPage import ChromiumPage

from common import (COLORS, FONTS, make_card, output_path,
                    CoordinateCapture, LogPanel)


class CommentKeywordPanel(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.driver = None
        self.is_running = False
        self._build_ui()

    def _build_ui(self):
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=16, pady=12)

        # 标题
        title = ttk.Label(container, text="按关键词采集评论",
                          style="Primary.TLabel", font=FONTS["title"])
        title.pack(anchor=W, pady=(0, 10))

        # 基础设置卡片
        setting_card = make_card(container, "基础设置")
        setting_card.pack(fill=X, pady=(0, 10))

        grid = ttk.Frame(setting_card, style="Card.TFrame")
        grid.pack(fill=X, padx=14, pady=10)

        ttk.Label(grid, text="搜索关键词：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 8), pady=8)
        self.keyword_entry = ttk.Entry(grid, style="Modern.TEntry", width=36)
        self.keyword_entry.grid(row=0, column=1, columnspan=3, sticky=W, pady=8)

        ttk.Label(grid, text="视频列表滚动次数：", style="Primary.TLabel").grid(
            row=1, column=0, sticky=W, padx=(0, 8), pady=8)
        self.scroll_times1_entry = ttk.Entry(grid, style="Modern.TEntry", width=12)
        self.scroll_times1_entry.insert(0, "5")
        self.scroll_times1_entry.grid(row=1, column=1, sticky=W, pady=8)

        ttk.Label(grid, text="评论区滚动次数：", style="Primary.TLabel").grid(
            row=1, column=2, sticky=W, padx=(18, 8), pady=8)
        self.scroll_times2_entry = ttk.Entry(grid, style="Modern.TEntry", width=12)
        self.scroll_times2_entry.insert(0, "5")
        self.scroll_times2_entry.grid(row=1, column=3, sticky=W, pady=8)

        # 坐标设置卡片
        coord_card = make_card(container, "滚动坐标设置")
        coord_card.pack(fill=X, pady=(0, 10))

        coord_grid = ttk.Frame(coord_card, style="Card.TFrame")
        coord_grid.pack(fill=X, padx=14, pady=8)
        self.coord = CoordinateCapture(coord_grid)
        self.coord.grid(row=0, column=0, sticky=W)

        # 按钮
        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.pack(fill=X, pady=(0, 10))

        self.start_btn = ttk.Button(btn_frame, text="开始爬取",
                                    command=self.start_crawling,
                                    style="Primary.TButton", width=16)
        self.start_btn.pack(side=LEFT, padx=(0, 10), pady=6)

        self.stop_btn = ttk.Button(btn_frame, text="停止爬取",
                                   command=self.stop_crawling,
                                   style="Warning.TButton", width=16, state=DISABLED)
        self.stop_btn.pack(side=LEFT, pady=6)

        # 日志
        self.log_panel = LogPanel(container, "运行日志")
        self.log_panel.pack(fill=BOTH, expand=True)

        self.log_panel.log("欢迎使用「按关键词采集评论」！")
        self.log_panel.log("配置参数后点击「开始爬取」。")

    def start_crawling(self):
        keyword = self.keyword_entry.get().strip()
        if not keyword:
            messagebox.showerror("输入错误", "请输入搜索关键词！")
            return
        try:
            scroll_times1 = int(self.scroll_times1_entry.get())
            scroll_times2 = int(self.scroll_times2_entry.get())
            if scroll_times1 <= 0 or scroll_times2 <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("输入错误", "滚动次数必须为正整数！")
            return

        self.start_btn.config(state=DISABLED)
        self.stop_btn.config(state=NORMAL)
        self.is_running = True

        threading.Thread(target=self.crawl_main,
                         args=(keyword, scroll_times1, scroll_times2),
                         daemon=True).start()

    def stop_crawling(self):
        self.is_running = False
        self.log_panel.log("正在停止爬取任务...", "warning")
        self.stop_btn.config(state=DISABLED)

    def crawl_main(self, keyword, scroll_times1, scroll_times2):
        try:
            if self.driver is None:
                self.log_panel.log("正在初始化浏览器...")
                self.driver = ChromiumPage()
                comment_api = 'https://www.douyin.com/aweme/v1/web/comment/list/'
                self.driver.listen.start(comment_api, method='GET')

            self.log_panel.log(f"开始爬取关键词：{keyword}", "success")

            self.log_panel.log("正在获取视频列表...")
            video_ids = self.get_video_ids(keyword, scroll_times1)
            self.log_panel.log(f"共找到{len(video_ids)}个有效视频", "success")

            if not video_ids:
                self.log_panel.log("未找到任何视频！", "warning")
                return

            success_count = 0
            for idx, vid in enumerate(video_ids, 1):
                if not self.is_running:
                    break
                self.log_panel.log(f"\n处理第{idx}/{len(video_ids)}个视频，ID：{vid}")
                try:
                    self.crawl_comments(vid, keyword, scroll_times2)
                    success_count += 1
                    time.sleep(1)
                except Exception as e:
                    self.log_panel.log(f"处理视频{vid}出错：{str(e)}", "error")

            self.log_panel.log(f"\n爬取完成！成功处理{success_count}/{len(video_ids)}个视频", "success")
        except Exception as e:
            self.log_panel.log(f"爬取过程出错：{str(e)}", "error")
            self.after(0, lambda: messagebox.showerror("错误", f"爬取过程出错：{str(e)}"))
        finally:
            self.is_running = False
            self.after(0, lambda: self.start_btn.config(state=NORMAL))
            self.after(0, lambda: self.stop_btn.config(state=DISABLED))

    def scroll_to_bottom(self, delay=1.5):
        if self.driver and self.is_running:
            self.driver.run_js('window.scrollTo(0, document.body.scrollHeight);')
            time.sleep(delay)

    def get_video_ids(self, keyword, scroll_times):
        video_ids = []
        if not self.is_running:
            return video_ids

        search_url = (f'https://www.douyin.com/jingxuan/search/{keyword}'
                      f'?aid=44be88e9-0266-4020-8f8b-7f864e8670e9&type=general')
        self.driver.get(search_url)
        time.sleep(3)

        for i in range(scroll_times):
            if not self.is_running:
                break
            self.log_panel.log(f"视频列表滚动中... {i + 1}/{scroll_times}")
            self.scroll_to_bottom()

            cards = self.driver.eles('css:div.AMqhOzPC')
            for card in cards:
                card_id = card.attr('id')
                if card_id and '_' in card_id:
                    vid = card_id.split('_')[-1]
                    if vid.isdigit() and vid not in video_ids:
                        video_ids.append(vid)

        return list(set(video_ids))

    def crawl_comments(self, video_id, keyword, scroll_times2):
        all_comments = []
        video_url = f'https://www.douyin.com/video/{video_id}?modeFrom=searchResult'

        if not self.is_running:
            return

        self.driver.get(video_url)
        time.sleep(2)

        for i in range(scroll_times2):
            if not self.is_running:
                break
            self.log_panel.log(f"评论滚动中... {i + 1}/{scroll_times2}")
            x = self.coord.get_x()
            y = self.coord.get_y()
            pyautogui.moveTo(x, y, duration=1)
            pyautogui.scroll(-2000)
            time.sleep(2)

            resp = self.driver.listen.wait(timeout=5)
            if resp:
                try:
                    data = resp.response.body
                    if isinstance(data, dict) and 'comments' in data:
                        new_comments = data['comments']
                        all_comments.extend(new_comments)
                        self.log_panel.log(f"获取到{len(new_comments)}条评论，累计{len(all_comments)}条")
                except Exception as e:
                    self.log_panel.log(f"解析视频{video_id}评论失败：{e}", "error")
                    continue

        if all_comments:
            self.save_comments_to_csv(all_comments, keyword, video_id)
            self.log_panel.log(f"视频{video_id}：成功爬取{len(all_comments)}条评论", "success")
        else:
            self.log_panel.log(f"视频{video_id}：未获取到评论", "warning")

    def save_comments_to_csv(self, comments, keyword, video_id):
        csv_filename = output_path(f'抖音评论_提取结果_{keyword}.csv')
        csv_headers = ['评论内容(text)', '用户名(nickname)', 'IP属地(ip_label)',
                       '时间', '用户抖音号(uid)', '点赞']

        with open(csv_filename, 'a+', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=csv_headers)
            writer.writeheader()
            for comment in comments:
                create_time = comment.get('create_time', 0)
                local_time = datetime.fromtimestamp(create_time) if create_time else '未知'
                writer.writerow({
                    '评论内容(text)': comment.get('text', '未知'),
                    '用户名(nickname)': comment.get('user', {}).get('nickname', '未知'),
                    'IP属地(ip_label)': comment.get('ip_label', '未知'),
                    '时间': local_time,
                    '用户抖音号(uid)': comment.get('user', {}).get(
                        'short_id', comment.get('user', {}).get('uid', '未知')),
                    '点赞': comment.get('digg_count', 0),
                })

        self.log_panel.log(f"评论已保存到文件：{csv_filename}", "success")

    def on_close(self):
        """退出前清理：停止任务与坐标捕获（确认提示由主窗口统一处理）。"""
        self.is_running = False
        self.coord.stop()
