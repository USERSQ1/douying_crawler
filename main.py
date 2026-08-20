"""抖音数据采集工具箱 —— 统一入口。

在一个窗口中通过标签页切换 5 个采集功能：
  ① 关键词采集评论（按关键词搜视频，逐个抓评论）
  ② 直播弹幕采集（按直播链接抓实时弹幕）
  ③ 单视频评论（按视频链接抓单个视频评论）
  ④ 关键词采集视频（按关键词抓视频信息）
  ⑤ 关键词采集用户（按关键词抓用户信息）

采集结果统一保存到本目录下的 output/ 子文件夹。
"""
from tkinter import Tk, BOTH
from tkinter import ttk, messagebox

from common import COLORS, setup_styles, ensure_output_dir
from feature_comment_keyword import CommentKeywordPanel
from feature_danmaku import DanmakuPanel
from feature_comment_video import CommentVideoPanel
from feature_video_info import VideoInfoPanel
from feature_user_info import UserInfoPanel


class DouyinToolApp:
    def __init__(self):
        self.root = Tk()
        self.root.title("抖音数据采集工具箱")
        self.root.geometry("960x740")
        self.root.configure(bg=COLORS["background"])

        setup_styles(self.root)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # 每个标签页一个功能面板（均实现为 ttk.Frame 子类，带 is_running / on_close）
        self.panels = [
            CommentKeywordPanel(self.notebook),
            DanmakuPanel(self.notebook),
            CommentVideoPanel(self.notebook),
            VideoInfoPanel(self.notebook),
            UserInfoPanel(self.notebook),
        ]

        titles = ["① 关键词采集评论", "② 直播弹幕采集", "③ 单视频评论",
                  "④ 关键词采集视频", "⑤ 关键词采集用户"]
        for panel, title in zip(self.panels, titles):
            self.notebook.add(panel, text=title)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def on_closing(self):
        """退出时统一处理：有任务运行中先确认，再逐个清理面板。"""
        running = [p for p in self.panels if getattr(p, "is_running", False)]
        if running and not messagebox.askyesno(
                "确认退出", "有采集任务正在进行中，确定要退出吗？"):
            return

        for panel in self.panels:
            try:
                panel.on_close()
            except Exception:
                pass

        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    ensure_output_dir()
    DouyinToolApp().run()
