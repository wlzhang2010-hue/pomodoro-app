"""
🍅 Pomodoro Timer - 桌面番茄钟
一个漂亮的番茄工作法计时器
"""

import tkinter as tk
import customtkinter as ctk
import time
import json
import os
from datetime import date
from winsound import PlaySound, SND_ALIAS, SND_ASYNC

# ========== 配置 ==========
CONFIG = {
    "pomodoro": 25 * 60,
    "short_break": 5 * 60,
    "long_break": 15 * 60,
    "long_break_interval": 4,
}

COLORS = {
    "pomodoro": {"primary": "#e74c3c", "bg": "#2c1810", "glow": "#e74c3c"},
    "short_break": {"primary": "#2ecc71", "bg": "#1a2e1a", "glow": "#2ecc71"},
    "long_break": {"primary": "#3498db", "bg": "#0f1b2e", "glow": "#3498db"},
}

MODE_NAMES = {"pomodoro": "专注", "short_break": "短休息", "long_break": "长休息"}
STATUS_TEXT = {
    "pomodoro": {"running": "专注中...", "paused": "已暂停", "idle": "准备开始"},
    "short_break": {"running": "休息中...", "paused": "已暂停", "idle": "休息一下"},
    "long_break": {"running": "休息中...", "paused": "已暂停", "idle": "休息一下"},
}

# ========== 数据持久化 ==========
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_data.json")

def load_data():
    default = {"completed": 0, "streak": 0, "total_minutes": 0, "today": str(date.today()), "today_count": 0}
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
            for k, v in default.items():
                data.setdefault(k, v)
            if data["today"] != str(date.today()):
                data["streak"] = 0
                data["today_count"] = 0
            return data
    except Exception:
        pass
    return default

def save_data(data):
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


# ========== 番茄钟应用 ==========
class PomodoroApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.data = load_data()

        # === 窗口设置 ===
        self.title("🍅 番茄钟")
        self.geometry("400x520")
        self.resizable(False, False)
        self.overrideredirect(True)  # 无边框窗口
        self.attributes("-topmost", False)

        # 窗口居中
        self.update_idletasks()
        w, h = 400, 520
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        # === 状态 ===
        self.mode = "pomodoro"
        self.total_time = CONFIG["pomodoro"]
        self.time_left = self.total_time
        self.is_running = False
        self.is_paused = False
        self.session_count = 0
        self.timer_id = None
        self.start_time = None

        # === UI 设置 ===
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        # === 构建 UI ===
        self.setup_ui()

        # === 窗口拖拽 ===
        self.bind("<Button-1>", self.start_move)
        self.bind("<B1-Motion>", self.on_move)
        self.x, self.y = 0, 0

        # === 键盘快捷键 ===
        self.bind("<space>", lambda e: self.toggle_timer())
        self.bind("<r>", lambda e: self.reset_timer())
        self.bind("<Escape>", lambda e: self.quit_app())

        # === 初始化 ===
        self.update_display()
        self.update_theme()

    # ---------- UI 设置 ----------
    def setup_ui(self):
        # 主容器
        self.main_frame = ctk.CTkFrame(self, fg_color="#1a1a2e", corner_radius=0)
        self.main_frame.pack(fill="both", expand=True)

        # === 标题栏 ===
        title_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent", height=36)
        title_frame.pack(fill="x", padx=0, pady=0)
        title_frame.pack_propagate(False)

        ctk.CTkLabel(title_frame, text="🍅 番茄钟", font=("Microsoft YaHei", 12, "bold"),
                     text_color="white").pack(side="left", padx=14)

        close_btn = ctk.CTkButton(title_frame, text="✕", width=32, height=24,
                                  fg_color="transparent", hover_color="#e74c3c",
                                  text_color="white", font=("Arial", 14),
                                  command=self.quit_app, corner_radius=4)
        close_btn.pack(side="right", padx=8)

        min_btn = ctk.CTkButton(title_frame, text="─", width=32, height=24,
                                fg_color="transparent", hover_color="#333344",
                                text_color="white", font=("Arial", 14),
                                command=self.iconify, corner_radius=4)
        min_btn.pack(side="right")

        # === 模式切换 ===
        mode_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        mode_frame.pack(pady=(12, 6))

        self.mode_btns = {}
        modes = [("pomodoro", "专注"), ("short_break", "短休息"), ("long_break", "长休息")]
        for i, (key, label) in enumerate(modes):
            btn = ctk.CTkButton(mode_frame, text=label, width=80, height=32,
                                fg_color="#333344" if key == "pomodoro" else "transparent",
                                hover_color="#444455",
                                text_color="white" if key == "pomodoro" else "#888888",
                                font=("Microsoft YaHei", 12),
                                corner_radius=8, border_width=0,
                                command=lambda k=key: self.switch_mode(k))
            btn.pack(side="left", padx=3)
            self.mode_btns[key] = btn

        # === 番茄钟圆环 ===
        self.canvas_size = 220
        self.center = self.canvas_size // 2
        self.radius = 95
        self.canvas_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.canvas_frame.pack(pady=(16, 4))

        self.canvas = tk.Canvas(self.canvas_frame, width=self.canvas_size, height=self.canvas_size,
                                bg="#1a1a2e", highlightthickness=0)
        self.canvas.pack()

        # 圆环背景
        self.ring_bg = self.canvas.create_oval(
            self.center - self.radius, self.center - self.radius,
            self.center + self.radius, self.center + self.radius,
            outline="#333344", width=8
        )

        # 进度弧 (使用 arc)
        self.ring = self.canvas.create_arc(
            self.center - self.radius, self.center - self.radius,
            self.center + self.radius, self.center + self.radius,
            start=90, extent=360,
            outline="#e74c3c", width=8, style="arc"
        )

        # 时间显示
        self.time_text = self.canvas.create_text(
            self.center, self.center - 12,
            text="25:00", font=("Arial", 44, "normal"),
            fill="white", anchor="center"
        )

        self.status_text = self.canvas.create_text(
            self.center, self.center + 32,
            text="准备开始", font=("Microsoft YaHei", 12),
            fill="gray", anchor="center"
        )

        # === 控制按钮 ===
        control_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        control_frame.pack(pady=(8, 4))

        self.start_btn = ctk.CTkButton(control_frame, text="▶ 开始", width=110, height=38,
                                       fg_color="#333344",
                                       hover_color="#444455",
                                       text_color="white", font=("Microsoft YaHei", 13, "bold"),
                                       corner_radius=10, command=self.toggle_timer)
        self.start_btn.pack(side="left", padx=4)

        self.pause_btn = ctk.CTkButton(control_frame, text="⏸ 暂停", width=80, height=38,
                                       fg_color="#2a2a3a",
                                       hover_color="#333344",
                                       text_color="#888888", font=("Microsoft YaHei", 12),
                                       corner_radius=10, command=self.pause_resume,
                                       state="disabled")
        self.pause_btn.pack(side="left", padx=4)

        self.reset_btn = ctk.CTkButton(control_frame, text="↻ 重置", width=80, height=38,
                                       fg_color="#2a2a3a",
                                       hover_color="#333344",
                                       text_color="#888888", font=("Microsoft YaHei", 12),
                                       corner_radius=10, command=self.reset_timer)
        self.reset_btn.pack(side="left", padx=4)

        # === 统计信息 ===
        stats_frame = ctk.CTkFrame(self.main_frame, fg_color="#111122",
                                   corner_radius=14, height=60)
        stats_frame.pack(pady=(16, 0), padx=40, fill="x")
        stats_frame.pack_propagate(False)

        inner = ctk.CTkFrame(stats_frame, fg_color="transparent")
        inner.pack(expand=True, fill="both")

        # 完成数量
        s1 = ctk.CTkFrame(inner, fg_color="transparent")
        s1.pack(side="left", expand=True)
        self.completed_label = ctk.CTkLabel(s1, text=str(self.data["completed"]),
                                           font=("Arial", 20, "bold"), text_color="white")
        self.completed_label.pack()
        ctk.CTkLabel(s1, text="已完成", font=("Microsoft YaHei", 10),
                    text_color="gray").pack()

        # 连续
        s2 = ctk.CTkFrame(inner, fg_color="transparent")
        s2.pack(side="left", expand=True)
        self.streak_label = ctk.CTkLabel(s2, text=str(self.data["streak"]),
                                        font=("Arial", 20, "bold"), text_color="white")
        self.streak_label.pack()
        ctk.CTkLabel(s2, text="连续", font=("Microsoft YaHei", 10),
                    text_color="gray").pack()

        # 今日
        s3 = ctk.CTkFrame(inner, fg_color="transparent")
        s3.pack(side="left", expand=True)
        self.today_label = ctk.CTkLabel(s3, text=str(self.data["today_count"]),
                                       font=("Arial", 20, "bold"), text_color="white")
        self.today_label.pack()
        ctk.CTkLabel(s3, text="今日", font=("Microsoft YaHei", 10),
                    text_color="gray").pack()

        # 总时间
        s4 = ctk.CTkFrame(inner, fg_color="transparent")
        s4.pack(side="left", expand=True)
        self.total_label = ctk.CTkLabel(s4, text=str(self.data["total_minutes"]),
                                       font=("Arial", 20, "bold"), text_color="white")
        self.total_label.pack()
        ctk.CTkLabel(s4, text="总分钟", font=("Microsoft YaHei", 10),
                    text_color="gray").pack()

    # ---------- 窗口拖拽 ----------
    def start_move(self, event):
        if event.widget == self.canvas or event.widget.master == self:
            self.x = event.x
            self.y = event.y

    def on_move(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.winfo_x() + deltax
        y = self.winfo_y() + deltay
        self.geometry(f"+{x}+{y}")

    # ---------- 主题更新 ----------
    def update_theme(self):
        colors = COLORS[self.mode]
        bg_color = colors["bg"]

        # 更新窗口背景
        self.main_frame.configure(fg_color=bg_color)
        self.canvas.configure(bg=bg_color)

        # 更新进度环颜色
        self.canvas.itemconfig(self.ring, outline=colors["primary"])
        self.canvas.itemconfig(self.ring_bg, outline="#333344")

    # ---------- 显示更新 ----------
    def update_display(self):
        mins = self.time_left // 60
        secs = self.time_left % 60
        self.canvas.itemconfig(self.time_text, text=f"{mins:02d}:{secs:02d}")

        # 更新进度弧
        progress = self.time_left / self.total_time
        angle = 360 * (1 - progress)
        self.canvas.itemconfig(self.ring, extent=angle)

        # 更新状态文字
        if self.is_running:
            status = STATUS_TEXT[self.mode]["running"]
        elif self.is_paused:
            status = STATUS_TEXT[self.mode]["paused"]
        else:
            status = STATUS_TEXT[self.mode]["idle"]
        self.canvas.itemconfig(self.status_text, text=status)

    def update_stats_display(self):
        self.completed_label.configure(text=str(self.data["completed"]))
        self.streak_label.configure(text=str(self.data["streak"]))
        self.today_label.configure(text=str(self.data["today_count"]))
        self.total_label.configure(text=str(self.data["total_minutes"]))

    # ---------- 模式切换 ----------
    def switch_mode(self, mode):
        if self.is_running:
            self.stop_timer()

        self.mode = mode
        self.total_time = CONFIG[mode]
        self.time_left = self.total_time
        self.is_running = False
        self.is_paused = False

        # 更新模式按钮样式
        for key, btn in self.mode_btns.items():
            if key == mode:
                btn.configure(fg_color="#333344", text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="gray")

        self.update_theme()
        self.update_display()
        self.update_button_states()

    # ---------- 计时器控制 ----------
    def toggle_timer(self):
        if self.is_paused:
            self.resume_timer()
        elif self.is_running:
            self.pause_timer()
        else:
            self.start_timer()

    def start_timer(self):
        if self.time_left <= 0:
            self.time_left = self.total_time

        self.is_running = True
        self.is_paused = False
        self.start_time = time.time()
        self.tick()
        self.update_display()
        self.update_button_states()

    def tick(self):
        if not self.is_running:
            return

        elapsed = time.time() - self.start_time
        remaining = self.total_time - elapsed

        if remaining <= 0:
            self.time_left = 0
            self.update_display()
            self.on_timer_complete()
            return

        self.time_left = int(remaining)
        self.update_display()

        # 每 100ms 检查一次
        self.timer_id = self.after(100, self.tick)

    def pause_timer(self):
        if self.is_running:
            self.is_running = False
            self.is_paused = True
            if self.timer_id:
                self.after_cancel(self.timer_id)
                self.timer_id = None
            self.update_display()
            self.update_button_states()

    def resume_timer(self):
        if self.is_paused:
            elapsed = self.total_time - self.time_left
            self.start_time = time.time() - elapsed
            self.is_running = True
            self.is_paused = False
            self.tick()
            self.update_display()
            self.update_button_states()

    def stop_timer(self):
        self.is_running = False
        self.is_paused = False
        if self.timer_id:
            self.after_cancel(self.timer_id)
            self.timer_id = None
        self.update_button_states()

    def reset_timer(self):
        self.stop_timer()
        self.time_left = self.total_time
        self.update_display()
        self.update_button_states()
        self.canvas.itemconfig(self.status_text, text=STATUS_TEXT[self.mode]["idle"])

    def pause_resume(self):
        if self.is_running:
            self.pause_timer()
        elif self.is_paused:
            self.resume_timer()

    def update_button_states(self):
        if self.is_running:
            self.start_btn.configure(text="▶ 运行中", state="disabled",
                                    fg_color="#2a2a3a")
            self.pause_btn.configure(text="⏸ 暂停", state="normal",
                                    text_color="white")
        elif self.is_paused:
            self.start_btn.configure(text="▶ 继续", state="normal",
                                    fg_color="#444455")
            self.pause_btn.configure(text="⏵ 继续", state="normal",
                                    text_color="white")
        else:
            self.start_btn.configure(text="▶ 开始", state="normal",
                                    fg_color="#333344")
            self.pause_btn.configure(text="⏸ 暂停", state="disabled",
                                    text_color="gray")

    # ---------- 完成回调 ----------
    def on_timer_complete(self):
        # 播放声音
        try:
            PlaySound("SystemAsterisk", SND_ALIAS | SND_ASYNC)
        except Exception:
            pass

        if self.mode == "pomodoro":
            self.data["completed"] += 1
            self.data["streak"] += 1
            self.data["total_minutes"] += CONFIG["pomodoro"] // 60
            self.data["today_count"] += 1
            self.data["today"] = str(date.today())
            save_data(self.data)
            self.update_stats_display()

            self.session_count += 1
            next_mode = "long_break" if self.session_count % CONFIG["long_break_interval"] == 0 else "short_break"

            msg = f"🎉 太棒了！完成第 {self.data['completed']} 个番茄钟！"
            if next_mode == "long_break":
                msg += "\n该长休息一下了 ☕"
            else:
                msg += "\n休息 5 分钟吧 🌿"

            # 弹出通知窗口
            self.show_notification("🍅 番茄钟完成！", msg)

            self.switch_mode(next_mode)
        else:
            self.show_notification("⏰ 休息结束", "休息时间到，开始新的番茄钟吧！")
            self.switch_mode("pomodoro")

    def show_notification(self, title, message):
        # 将窗口置顶显示通知
        self.attributes("-topmost", True)
        self.deiconify()
        self.lift()

        # 创建通知弹窗
        dialog = ctk.CTkToplevel(self)
        dialog.title("")
        dialog.geometry("320x180")
        dialog.resizable(False, False)
        dialog.overrideredirect(True)
        dialog.attributes("-topmost", True)

        # 居中于父窗口
        px = self.winfo_x() + (self.winfo_width() - 320) // 2
        py = self.winfo_y() + (self.winfo_height() - 180) // 2
        dialog.geometry(f"320x180+{px}+{py}")

        frame = ctk.CTkFrame(dialog, fg_color="#2c1810", corner_radius=16)
        frame.pack(fill="both", expand=True)

        ctk.CTkLabel(frame, text=title, font=("Microsoft YaHei", 17, "bold"),
                    text_color="white").pack(pady=(24, 8))
        ctk.CTkLabel(frame, text=message, font=("Microsoft YaHei", 12),
                    text_color="lightgray").pack(pady=(0, 16))

        ctk.CTkButton(frame, text="知道了 👍", width=160, height=36,
                      fg_color="#333344",
                      hover_color="#444455",
                      text_color="white", font=("Microsoft YaHei", 12),
                      corner_radius=8,
                      command=lambda: [dialog.destroy(),
                                       self.attributes("-topmost", False)]).pack()

        # 让窗口可拖拽
        def start_move(event):
            dialog.x = event.x
            dialog.y = event.y

        def on_move(event):
            deltax = event.x - dialog.x
            deltay = event.y - dialog.y
            x = dialog.winfo_x() + deltax
            y = dialog.winfo_y() + deltay
            dialog.geometry(f"+{x}+{y}")

        frame.bind("<Button-1>", start_move)
        frame.bind("<B1-Motion>", on_move)

    # ---------- 关闭 ----------
    def quit_app(self):
        self.stop_timer()
        save_data(self.data)
        self.destroy()


# ========== 启动 ==========
if __name__ == "__main__":
    app = PomodoroApp()
    app.mainloop()
