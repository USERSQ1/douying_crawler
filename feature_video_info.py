"""功能四：按关键词采集抖音视频信息。来源：数据采集_图形化界面_抖音.py"""
import csv
import json
import threading
import time
from tkinter import BOTH, DISABLED, LEFT, NORMAL, W, X, StringVar
from tkinter import ttk, messagebox

from DrissionPage import ChromiumPage

from common import COLORS, FONTS, make_card, output_path, LogPanel


class VideoInfoPanel(ttk.Frame):
    FIELDNAMES = ['用户名', '用户uid', '用户ID', '粉丝数量', '发表时间', '视频awemeid',
                  '视频url', '视频描述', '视频时长', '点赞数量', '收藏数量', '评论数量',
                  '下载数量', '分享数量']

    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.is_running = False
        self.scraper_thread = None
        self.driver = None
        self._build_ui()

    def _build_ui(self):
        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=16, pady=12)

        title = ttk.Label(container, text="按关键词采集视频信息",
                          style="Primary.TLabel", font=FONTS["title"])
        title.pack(anchor=W, pady=(0, 10))

        setting_card = make_card(container, "搜索设置")
        setting_card.pack(fill=X, pady=(0, 10))

        grid = ttk.Frame(setting_card, style="Card.TFrame")
        grid.pack(fill=X, padx=14, pady=10)

        ttk.Label(grid, text="关键词：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 8), pady=8)
        self.keyword_entry = ttk.Entry(grid, style="Modern.TEntry", width=30)
        self.keyword_entry.grid(row=0, column=1, sticky=W, pady=8)

        ttk.Label(grid, text="最大页数：", style="Primary.TLabel").grid(
            row=0, column=2, sticky=W, padx=(18, 8), pady=8)
        self.page_entry = ttk.Entry(grid, style="Modern.TEntry", width=10)
        self.page_entry.insert(0, "50")
        self.page_entry.grid(row=0, column=3, sticky=W, pady=8)

        btn_frame = ttk.Frame(container, style="Card.TFrame")
        btn_frame.pack(fill=X, pady=(0, 10))

        self.start_btn = ttk.Button(btn_frame, text="开始爬取",
                                    command=self.start_scraping,
                                    style="Primary.TButton", width=16)
        self.start_btn.pack(side=LEFT, padx=(0, 10), pady=6)

        self.stop_btn = ttk.Button(btn_frame, text="停止",
                                   command=self.stop_scraping,
                                   style="Warning.TButton", width=16, state=DISABLED)
        self.stop_btn.pack(side=LEFT, pady=6)

        self.log_panel = LogPanel(container, "运行日志")
        self.log_panel.pack(fill=BOTH, expand=True)

        self.log_panel.log("欢迎使用「按关键词采集视频信息」！")
        self.log_panel.log("输入关键词与最大页数后点击「开始爬取」。")

    def start_scraping(self):
        keyword = self.keyword_entry.get().strip()
        max_pages = self.page_entry.get().strip()

        if not keyword:
            messagebox.showerror("错误", "请输入搜索关键词")
            return
        try:
            max_pages = int(max_pages)
            if max_pages <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("错误", "请输入有效的最大页数")
            return

        self.is_running = True
        self.start_btn.config(state=DISABLED)
        self.stop_btn.config(state=NORMAL)
        self.keyword_entry.config(state=DISABLED)
        self.page_entry.config(state=DISABLED)

        self.scraper_thread = threading.Thread(target=self.scrape_data,
                                               args=(keyword, max_pages), daemon=True)
        self.scraper_thread.start()

    def stop_scraping(self):
        self.is_running = False
        self.log_panel.log("用户请求停止爬取", "warning")

    @staticmethod
    def get_time(ctime):
        return time.strftime("%Y.%m.%d", time.localtime(ctime))

    def save_video_info(self, video_data):
        try:
            minutes = video_data['video']['duration'] // 1000 // 60
            seconds = video_data['video']['duration'] // 1000 % 60
            return {
                '用户名': video_data['author']['nickname'].strip(),
                '用户uid': 'a' + str(video_data['author']['uid']),
                '用户ID': video_data['author']['sec_uid'],
                '粉丝数量': video_data['author']['follower_count'],
                '发表时间': self.get_time(video_data['create_time']),
                '视频awemeid': 'a' + video_data['aweme_id'],
                '视频url': 'https://www.douyin.com/video/' + str(video_data['aweme_id']),
                '视频描述': video_data['desc'].strip().replace('\n', ''),
                '视频时长': f"{minutes:02d}:{seconds:02d}",
                '点赞数量': video_data['statistics']['digg_count'],
                '收藏数量': video_data['statistics']['collect_count'],
                '评论数量': video_data['statistics']['comment_count'],
                '下载数量': video_data['statistics']['download_count'],
                '分享数量': video_data['statistics']['share_count'],
            }
        except Exception as e:
            self.log_panel.log(f"提取视频信息出错: {str(e)}", "error")
            return None

    def scrape_data(self, keyword, max_pages):
        try:
            filename = output_path(f'{keyword}.csv')
            with open(filename, mode='w', encoding='utf-8', newline='') as f:
                csv.DictWriter(f, fieldnames=self.FIELDNAMES).writeheader()

            self.log_panel.log(f"已创建CSV文件: {filename}")

            self.driver = ChromiumPage()
            self.driver.listen.start('www.douyin.com/aweme/v1/web/search/item', method='GET')

            url = f'https://www.douyin.com/search/{keyword}?type=video'
            self.log_panel.log(f"访问URL: {url}")
            self.driver.get(url)
            time.sleep(3)

            with open(filename, mode='a', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.FIELDNAMES)
                page = 0
                for page in range(max_pages):
                    if not self.is_running:
                        break

                    self.log_panel.log(f"正在采集第{page + 1}页的数据内容")
                    self.driver.scroll.to_bottom()
                    time.sleep(2)

                    try:
                        resp = self.driver.listen.wait(timeout=10)
                        json_data = resp.response.body

                        with open(output_path('视频.json'), 'w', encoding='utf-8') as jf:
                            json.dump(json_data, jf, ensure_ascii=False, indent=2)
                    except Exception as e:
                        self.log_panel.log(f"获取数据出错: {str(e)}", "error")
                        continue

                    if not json_data.get('has_more', False):
                        self.log_panel.log("没有更多数据了，结束爬取", "success")
                        break

                    count = 0
                    for item in json_data.get('data', []):
                        if not self.is_running:
                            break
                        try:
                            video_info = self.save_video_info(item['aweme_info'])
                            if video_info:
                                writer.writerow(video_info)
                                count += 1
                                self.log_panel.log(f"已写入: {video_info['用户名']} - {video_info['视频url']}")
                        except Exception as e:
                            self.log_panel.log(f"处理视频数据出错: {str(e)}", "error")
                            continue

                    self.log_panel.log(f"第{page + 1}页完成，新增{count}条数据")
                    time.sleep(1)

            self.log_panel.log(f"爬取完成，共处理{page + 1}页数据", "success")
            self.log_panel.log(f"数据已保存到: {filename}")

        except Exception as e:
            self.log_panel.log(f"爬取过程出错: {str(e)}", "error")
        finally:
            self.is_running = False
            self.after(0, lambda: self.start_btn.config(state=NORMAL))
            self.after(0, lambda: self.stop_btn.config(state=DISABLED))
            self.after(0, lambda: self.keyword_entry.config(state=NORMAL))
            self.after(0, lambda: self.page_entry.config(state=NORMAL))

    def on_close(self):
        """退出前清理（确认提示由主窗口统一处理）。"""
        self.is_running = False
