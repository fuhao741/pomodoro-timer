#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Pomodoro Timer — 桌面番茄钟"""

import tkinter as tk
from tkinter import ttk
import time
import threading
import winsound

FOCUS_MINUTES = 25
SHORT_BREAK_MINUTES = 5
LONG_BREAK_MINUTES = 15
LONG_BREAK_INTERVAL = 4  # 每 4 个番茄后进入长休息

COLORS = {
    "focus":       "#E74C3C",  # 红色 — 专注
    "short_break": "#2ECC71",  # 绿色 — 短休息
    "long_break":  "#3498DB",  # 蓝色 — 长休息
    "bg":          "#1E1E2E",
    "surface":     "#2A2A3E",
    "text":        "#CDD6F4",
    "muted":       "#6C7086",
    "button_bg":   "#3A3A52",
    "button_hover":"#4A4A66",
    "progress_bg": "#3A3A52",
}


class PomodoroTimer:
    def __init__(self, root):
        self.root = root
        self.root.title("番茄钟 — Pomodoro Timer")
        self.root.geometry("420x500")
        self.root.configure(bg=COLORS["bg"])
        self.root.resizable(False, False)

        # 居中窗口
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - 420) // 2
        y = (sh - 500) // 2
        self.root.geometry(f"+{x}+{y}")

        # 状态变量
        self.mode = "focus"          # focus | short_break | long_break
        self.remaining = FOCUS_MINUTES * 60
        self.total = FOCUS_MINUTES * 60
        self.running = False
        self.session_count = 0
        self._timer_id = None

        self._build_ui()
        self._update_display()

    # ── UI 构建 ──────────────────────────────────────────
    def _build_ui(self):
        # 模式标签
        self.mode_label = tk.Label(
            self.root,
            text="专注",
            font=("Microsoft YaHei", 16, "bold"),
            fg=COLORS["focus"],
            bg=COLORS["bg"],
        )
        self.mode_label.pack(pady=(28, 4))

        # 会话计数
        self.session_label = tk.Label(
            self.root,
            text="已完成 0 个番茄",
            font=("Microsoft YaHei", 10),
            fg=COLORS["muted"],
            bg=COLORS["bg"],
        )
        self.session_label.pack(pady=(0, 16))

        # ── 计时器圆盘 ──
        canvas_size = 260
        self.canvas = tk.Canvas(
            self.root,
            width=canvas_size,
            height=canvas_size,
            bg=COLORS["bg"],
            highlightthickness=0,
        )
        self.canvas.pack(pady=(0, 8))

        # 进度圆环背景
        self.canvas.create_oval(
            20, 20, canvas_size - 20, canvas_size - 20,
            outline=COLORS["progress_bg"], width=10,
        )

        # 进度圆环前景 (动态更新)
        self.arc = self.canvas.create_arc(
            20, 20, canvas_size - 20, canvas_size - 20,
            start=90, extent=359.999,
            outline=COLORS["focus"], width=10,
            style="arc",
        )

        # 中心时间文字
        self.time_text = self.canvas.create_text(
            canvas_size // 2, canvas_size // 2,
            text="25:00",
            font=("Consolas", 42, "bold"),
            fill=COLORS["text"],
        )

        # ── 按钮区 ──
        btn_frame = tk.Frame(self.root, bg=COLORS["bg"])
        btn_frame.pack(pady=(8, 4))

        self.start_btn = tk.Button(
            btn_frame,
            text="▶  开始",
            font=("Microsoft YaHei", 11, "bold"),
            fg=COLORS["text"],
            bg=COLORS["button_bg"],
            activebackground=COLORS["button_hover"],
            activeforeground=COLORS["text"],
            relief="flat",
            borderwidth=0,
            padx=24, pady=8,
            cursor="hand2",
            command=self._toggle_running,
        )
        self.start_btn.pack(side="left", padx=4)

        self.reset_btn = tk.Button(
            btn_frame,
            text="↺  重置",
            font=("Microsoft YaHei", 11),
            fg=COLORS["text"],
            bg=COLORS["button_bg"],
            activebackground=COLORS["button_hover"],
            activeforeground=COLORS["text"],
            relief="flat",
            borderwidth=0,
            padx=24, pady=8,
            cursor="hand2",
            command=self._reset,
        )
        self.reset_btn.pack(side="left", padx=4)

        # ── 模式切换按钮 ──
        mode_frame = tk.Frame(self.root, bg=COLORS["bg"])
        mode_frame.pack(pady=(12, 4))

        self.focus_btn = tk.Button(
            mode_frame,
            text=f"🍅 专注\n{FOCUS_MINUTES} 分钟",
            font=("Microsoft YaHei", 9),
            fg="#E74C3C",
            bg=COLORS["surface"],
            activebackground=COLORS["button_hover"],
            activeforeground="#E74C3C",
            relief="flat",
            borderwidth=0,
            padx=14, pady=6,
            cursor="hand2",
            command=lambda: self._switch_mode("focus"),
        )
        self.focus_btn.pack(side="left", padx=3)

        self.short_btn = tk.Button(
            mode_frame,
            text=f"☕ 短休息\n{SHORT_BREAK_MINUTES} 分钟",
            font=("Microsoft YaHei", 9),
            fg=COLORS["muted"],
            bg=COLORS["button_bg"],
            activebackground=COLORS["button_hover"],
            activeforeground="#2ECC71",
            relief="flat",
            borderwidth=0,
            padx=14, pady=6,
            cursor="hand2",
            command=lambda: self._switch_mode("short_break"),
        )
        self.short_btn.pack(side="left", padx=3)

        self.long_btn = tk.Button(
            mode_frame,
            text=f"🌿 长休息\n{LONG_BREAK_MINUTES} 分钟",
            font=("Microsoft YaHei", 9),
            fg=COLORS["muted"],
            bg=COLORS["button_bg"],
            activebackground=COLORS["button_hover"],
            activeforeground="#3498DB",
            relief="flat",
            borderwidth=0,
            padx=14, pady=6,
            cursor="hand2",
            command=lambda: self._switch_mode("long_break"),
        )
        self.long_btn.pack(side="left", padx=3)

        # 置顶复选框
        self.top_var = tk.BooleanVar(value=False)
        top_cb = tk.Checkbutton(
            self.root,
            text="窗口置顶",
            variable=self.top_var,
            command=self._toggle_topmost,
            font=("Microsoft YaHei", 9),
            fg=COLORS["muted"],
            bg=COLORS["bg"],
            activebackground=COLORS["bg"],
            activeforeground=COLORS["muted"],
            selectcolor=COLORS["bg"],
        )
        top_cb.pack(side="bottom", anchor="se", padx=20, pady=12)

    # ── 核心逻辑 ──────────────────────────────────────────
    def _switch_mode(self, mode):
        """切换模式 (手动点击或自动触发)"""
        self.running = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        self.mode = mode
        durations = {
            "focus":       FOCUS_MINUTES,
            "short_break": SHORT_BREAK_MINUTES,
            "long_break":  LONG_BREAK_MINUTES,
        }
        minutes = durations[mode]
        self.remaining = minutes * 60
        self.total = minutes * 60

        self.start_btn.config(text="▶  开始")
        self._update_ui_for_mode()
        self._update_display()

    def _toggle_running(self):
        """开始 / 暂停"""
        if self.running:
            self.running = False
            if self._timer_id:
                self.root.after_cancel(self._timer_id)
                self._timer_id = None
            self.start_btn.config(text="▶  继续")
        else:
            self.running = True
            self.start_btn.config(text="⏸  暂停")
            self._tick()

    def _tick(self):
        """每秒回调"""
        if not self.running:
            return
        if self.remaining <= 0:
            self._on_complete()
            return

        self.remaining -= 1
        self._update_display()
        self._timer_id = self.root.after(1000, self._tick)

    def _on_complete(self):
        """计时结束"""
        self.running = False
        self._timer_id = None
        self.start_btn.config(text="▶  开始")

        # 播放系统提示音
        threading.Thread(target=self._play_sound, daemon=True).start()

        if self.mode == "focus":
            self.session_count += 1
            self.session_label.config(
                text=f"已完成 {self.session_count} 个番茄"
            )
            # 判断下一轮是短休息还是长休息
            next_mode = (
                "long_break"
                if self.session_count % LONG_BREAK_INTERVAL == 0
                else "short_break"
            )
        else:
            next_mode = "focus"

        self._switch_mode(next_mode)
        # 自动开始下一轮
        self.running = True
        self.start_btn.config(text="⏸  暂停")
        self._tick()

    def _reset(self):
        """重置当前模式"""
        self.running = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        durations = {
            "focus":       FOCUS_MINUTES,
            "short_break": SHORT_BREAK_MINUTES,
            "long_break":  LONG_BREAK_MINUTES,
        }
        self.remaining = durations[self.mode] * 60
        self.total = self.remaining
        self.start_btn.config(text="▶  开始")
        self._update_display()

    # ── 显示更新 ──────────────────────────────────────────
    def _update_display(self):
        """更新计时器文本和圆环"""
        mm = self.remaining // 60
        ss = self.remaining % 60
        self.canvas.itemconfig(self.time_text, text=f"{mm:02d}:{ss:02d}")

        # 更新圆环进度
        ratio = self.remaining / self.total if self.total > 0 else 0
        extent = 359.999 * ratio
        self.canvas.itemconfig(self.arc, extent=extent)

    def _update_ui_for_mode(self):
        """更新模式标签和按钮高亮"""
        color = COLORS[self.mode]
        names = {"focus": "专注", "short_break": "短休息", "long_break": "长休息"}
        self.mode_label.config(text=names[self.mode], fg=color)
        self.canvas.itemconfig(self.arc, outline=color)

        # 更新模式按钮样式
        buttons = [
            (self.focus_btn,  "focus"),
            (self.short_btn,  "short_break"),
            (self.long_btn,   "long_break"),
        ]
        for btn, mode in buttons:
            if mode == self.mode:
                btn.config(bg=COLORS["surface"], fg=COLORS[mode])
            else:
                btn.config(bg=COLORS["button_bg"], fg=COLORS["muted"])

    def _play_sound(self):
        """播放完成提示音"""
        for _ in range(3):
            winsound.Beep(880, 200)
            time.sleep(0.15)
            winsound.Beep(1100, 400)
            time.sleep(0.30)

    def _toggle_topmost(self):
        self.root.attributes("-topmost", self.top_var.get())


def main():
    root = tk.Tk()
    PomodoroTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
