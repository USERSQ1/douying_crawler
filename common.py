"""公共模块：统一配色、字体、样式，以及日志/坐标捕获/output 目录等可复用组件。"""
import os
import sys
import time
import threading
from datetime import datetime
from tkinter import (BOTH, DISABLED, END, LEFT, NORMAL, RIGHT, W, Y,
                     IntVar, Text)
from tkinter import ttk

import pyautogui

# 项目根目录（本文件所在目录）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# 颜色配置
COLORS = {
    "primary": "#2E86AB",        # 主色调-蓝色
    "secondary": "#A23B72",      # 辅助色-玫红
    "accent": "#F18F01",         # 强调色-橙色
    "background": "#F7F9FC",     # 背景色-浅灰蓝
    "card_bg": "#FFFFFF",        # 卡片背景-白色
    "text_primary": "#2D3748",   # 主要文字-深灰
    "text_secondary": "#718096",  # 次要文字-浅灰
    "border": "#E2E8F0",         # 边框色-超浅灰
    "success": "#38A169",        # 成功色-绿色
    "warning": "#DD6B20",        # 警告色-橙红
    "error": "#E53E3E",          # 错误色-红色
}

# 字体配置
FONTS = {
    "title": ("Microsoft YaHei", 14, "bold"),
    "subtitle": ("Microsoft YaHei", 12, "bold"),
    "normal": ("Microsoft YaHei", 10),
    "small": ("Microsoft YaHei", 9),
}


def lighten_color(color, factor):
    """提亮颜色（用于按钮 hover 效果）。"""
    color = color.lstrip('#')
    rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))
    new_rgb = tuple(min(255, int(c + (255 - c) * factor)) for c in rgb)
    return f'#{new_rgb[0]:02x}{new_rgb[1]:02x}{new_rgb[2]:02x}'


def ensure_output_dir():
    """确保 output 目录存在并返回其路径。"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


def output_path(filename):
    """返回 output 目录下指定文件名的绝对路径。"""
    return os.path.join(ensure_output_dir(), filename)


def make_card(parent, title):
    """创建带标题的卡片容器（LabelFrame）。"""
    return ttk.LabelFrame(parent, text=title, style="Modern.TLabelframe", relief="flat")


def is_left_clicked():
    """检测鼠标左键当前是否按下。

    pyautogui 只能发送输入、无法读取按键状态，故在 Windows 上通过 ctypes 调
    GetAsyncKeyState 检测左键（虚拟键码 0x01）；非 Windows 平台返回 False。
    """
    if sys.platform == "win32":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            user32.GetAsyncKeyState.restype = ctypes.c_short
            user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
            return bool(user32.GetAsyncKeyState(0x01) & 0x8000)
        except Exception:
            return False
    return False


def setup_styles(root):
    """集中配置全局 ttk 样式，各功能模块共用。"""
    style = ttk.Style(root)
    style.theme_use('clam')

    style.configure("Card.TFrame",
                    background=COLORS["card_bg"],
                    relief="flat")

    style.configure("Modern.TLabelframe",
                    background=COLORS["background"],
                    foreground=COLORS["text_primary"],
                    font=FONTS["subtitle"])
    style.configure("Modern.TLabelframe.Label",
                    font=FONTS["subtitle"],
                    foreground=COLORS["primary"])

    style.configure("Primary.TLabel",
                    background=COLORS["background"],
                    foreground=COLORS["text_primary"],
                    font=FONTS["normal"])
    style.configure("Secondary.TLabel",
                    background=COLORS["background"],
                    foreground=COLORS["text_secondary"],
                    font=FONTS["small"])

    style.configure("Modern.TEntry",
                    fieldbackground=COLORS["card_bg"],
                    background=COLORS["border"],
                    foreground=COLORS["text_primary"],
                    font=FONTS["normal"],
                    padding=5)

    for name, color in (("Primary.TButton", COLORS["primary"]),
                        ("Secondary.TButton", COLORS["secondary"]),
                        ("Warning.TButton", COLORS["warning"])):
        style.configure(name,
                        background=color,
                        foreground="white",
                        font=FONTS["normal"],
                        padding=8,
                        borderwidth=0)
        style.map(name,
                  background=[('active', lighten_color(color, 0.1))],
                  foreground=[('active', "white")])


class LogPanel(ttk.LabelFrame):
    """带滚动条与时间戳的日志面板，线程安全，支持按级别分色。"""

    _LEVEL_COLORS = {
        "info": COLORS["text_primary"],
        "success": COLORS["success"],
        "warning": COLORS["warning"],
        "error": COLORS["error"],
    }

    def __init__(self, parent, title="运行日志"):
        super().__init__(parent, text=title, style="Modern.TLabelframe", relief="flat")

        container = ttk.Frame(self, style="Card.TFrame")
        container.pack(fill=BOTH, expand=True, padx=12, pady=10)

        self.text = Text(container,
                         bg=COLORS["card_bg"],
                         fg=COLORS["text_primary"],
                         font=FONTS["small"],
                         wrap="word",
                         relief="flat",
                         bd=1,
                         highlightthickness=1,
                         highlightbackground=COLORS["border"])
        self.text.pack(side=LEFT, fill=BOTH, expand=True)

        scroll = ttk.Scrollbar(container, orient="vertical", command=self.text.yview)
        scroll.pack(side=RIGHT, fill="y")
        self.text.configure(yscrollcommand=scroll.set)

    def log(self, message, level="info"):
        """追加一条日志，可在任意线程调用（内部经 after 切换到主线程）。"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        color = self._LEVEL_COLORS.get(level, COLORS["text_primary"])
        line = f"[{timestamp}] {message}\n"

        def _insert():
            tag = f"log_{level}"
            self.text.tag_configure(tag, foreground=color)
            self.text.insert(END, line, tag)
            self.text.see(END)

        self.after(0, _insert)

    def clear(self):
        """清空日志。"""
        def _clear():
            self.text.delete("1.0", END)
        self.after(0, _clear)


class CoordinateCapture(ttk.Frame):
    """可复用的坐标设置组件：X/Y 输入框 + 捕获坐标按钮 + 实时鼠标坐标。"""

    def __init__(self, parent, default_x=2761, default_y=584):
        super().__init__(parent, style="Card.TFrame")
        self.x_var = IntVar(value=default_x)
        self.y_var = IntVar(value=default_y)
        self.is_capturing = False
        self._capture_thread = None

        self._build()
        self._update_mouse_position()

    def _build(self):
        ttk.Label(self, text="X坐标：", style="Primary.TLabel").grid(
            row=0, column=0, sticky=W, padx=(0, 6), pady=6)
        ttk.Entry(self, textvariable=self.x_var, style="Modern.TEntry", width=12).grid(
            row=0, column=1, sticky=W, pady=6)

        ttk.Label(self, text="Y坐标：", style="Primary.TLabel").grid(
            row=0, column=2, sticky=W, padx=(16, 6), pady=6)
        ttk.Entry(self, textvariable=self.y_var, style="Modern.TEntry", width=12).grid(
            row=0, column=3, sticky=W, pady=6)

        self.coord_label = ttk.Label(self, text="当前鼠标坐标：0, 0", style="Secondary.TLabel")
        self.coord_label.grid(row=0, column=4, sticky=W, padx=(16, 12), pady=6)

        self.capture_btn = ttk.Button(self,
                                      text="捕获坐标",
                                      command=self.toggle_capture,
                                      style="Secondary.TButton")
        self.capture_btn.grid(row=0, column=5, sticky=W, pady=6)

    def _update_mouse_position(self):
        if not self.is_capturing:
            try:
                x, y = pyautogui.position()
                self.coord_label.config(text=f"当前鼠标坐标：{x}, {y}")
            except Exception:
                pass
        self.after(100, self._update_mouse_position)

    def toggle_capture(self):
        if not self.is_capturing:
            self.is_capturing = True
            self.capture_btn.config(text="请点击屏幕任意位置（再点此按钮取消）")
            self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._capture_thread.start()
        else:
            self.is_capturing = False
            self.capture_btn.config(text="捕获坐标")

    def _capture_loop(self):
        # 稍作延迟，避免把「捕获坐标」按钮本身的这次点击误判为待记录位置
        time.sleep(0.3)
        while self.is_capturing:
            try:
                if is_left_clicked():
                    x, y = pyautogui.position()
                    self.x_var.set(x)
                    self.y_var.set(y)
                    self.is_capturing = False
                    self.after(0, lambda: self.capture_btn.config(text="捕获坐标"))
                    break
            except Exception:
                pass
            time.sleep(0.05)

    def get_x(self):
        return self.x_var.get()

    def get_y(self):
        return self.y_var.get()

    def stop(self):
        self.is_capturing = False
