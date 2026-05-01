import json
import math
import random
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import LOCAL_SAVE_FILE, RIDDLES_FILE
from database import DatabaseManager
from sounds import SoundEngine


class HauntedHouseGame:
    def __init__(self, root):
        self.root = root
        self.root.title("☠ Haunted House Puzzle Game ☠")
        self.root.geometry("960x820")
        self.root.configure(bg="#050a0e")

        self.db = DatabaseManager()
        self.sound = SoundEngine()

        self.player_name = "Player"
        self.inventory = []
        self.score = 0
        self.room_index = 0
        self.time_left = 75
        self.timer_running = False
        self.current_puzzle = None
        self.attempts = []

        self.scene_width = 900
        self.scene_height = 360
        self.ghost_direction = 1
        self.ghost_x = 110
        self.ghost_float = 0
        self.player_x = 305
        self.player_step = 0
        self.player_speed = 16
        self.bat_wing = 0
        self.door_open = False
        self.door_unlocked = False
        self.is_animating = False
        self.lights_on = True
        self.lightning_flash = False
        self.fog_offset = 0
        self.loading_step = 0
        self.next_room_index = None
        self.jumpscare_active = False
        self.jumpscare_step = 0

        self.rooms = [
            "Dusty Entrance Hall",
            "Broken Mirror Room",
            "Candlelit Library",
            "Cursed Basement Door",
        ]

        self.story_parts = [
            "You wake up inside a haunted house. The front door is locked. Something is moving nearby.",
            "A cracked mirror whispers: 'Only numbers can reveal the key.'",
            "Books fly from the shelves. One glowing page controls the hidden passage.",
            "A cold basement door pulses with dark energy. Solve the final puzzle to escape.",
        ]

        self.riddles = self.load_riddles()

        self.build_gui()
        threading.Thread(target=self.sound.warm_up, daemon=True).start()

    def load_riddles(self):
        try:
            with open(RIDDLES_FILE, "r", encoding="utf-8") as riddles_file:
                data = json.load(riddles_file)
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
        return {}

    def build_gui(self):
        self.title_label = tk.Label(
            self.root,
            text="☠  HAUNTED HOUSE  ☠",
            font=("Arial", 24, "bold"),
            fg="#dc2626",
            bg="#050a0e",
            pady=8,
        )
        self.title_label.pack(fill="x")

        self.scene_canvas = tk.Canvas(
            self.root,
            width=self.scene_width,
            height=self.scene_height,
            bg="#050a0e",
            highlightthickness=3,
            highlightbackground="#334155",
        )
        self.scene_canvas.pack(pady=4)
        self.draw_loading_interface("Press  ▶ Start Game  to enter", 0)

        self.story_text = tk.Text(
            self.root,
            height=4,
            width=106,
            wrap="word",
            font=("Consolas", 10),
            bg="#020617",
            fg="#e5e7eb",
            insertbackground="white",
            relief="flat",
            bd=0,
        )
        self.story_text.pack(pady=4)

        self.info_label = tk.Label(self.root, text="", font=("Arial", 11, "bold"), bg="#050a0e", fg="#facc15")
        self.info_label.pack()

        self.puzzle_label = tk.Label(
            self.root,
            text="",
            font=("Courier", 15, "bold"),
            bg="#0f172a",
            fg="#f0abfc",
            pady=8,
            padx=20,
            relief="groove",
        )
        self.puzzle_label.pack(pady=6, ipadx=10)

        self.answer_entry = tk.Entry(
            self.root,
            font=("Arial", 14),
            width=22,
            bg="#1e293b",
            fg="white",
            insertbackground="white",
            relief="flat",
            bd=4,
        )
        self.answer_entry.pack(pady=2)
        self.answer_entry.bind("<Return>", lambda event: self.check_answer())
        self.root.bind("<Left>", lambda event: self.move_player(-1))
        self.root.bind("<Right>", lambda event: self.move_player(1))
        self.root.bind("<a>", lambda event: self.move_player(-1))
        self.root.bind("<d>", lambda event: self.move_player(1))
        self.root.bind("<A>", lambda event: self.move_player(-1))
        self.root.bind("<D>", lambda event: self.move_player(1))
        self.root.bind("<e>", lambda event: self.try_enter_door())
        self.root.bind("<E>", lambda event: self.try_enter_door())

        button_frame = tk.Frame(self.root, bg="#050a0e")
        button_frame.pack(pady=6)

        button_style = {
            "width": 13,
            "font": ("Arial", 10, "bold"),
            "fg": "white",
            "relief": "flat",
            "cursor": "hand2",
            "activeforeground": "white",
        }

        tk.Button(
            button_frame,
            text="▶ Start Game",
            bg="#7f1d1d",
            activebackground="#991b1b",
            command=self.start_game,
            **button_style,
        ).grid(row=0, column=0, padx=5)
        tk.Button(
            button_frame,
            text="✔ Submit",
            bg="#14532d",
            activebackground="#166534",
            command=self.check_answer,
            **button_style,
        ).grid(row=0, column=1, padx=5)
        tk.Button(
            button_frame,
            text="💡 Hint",
            bg="#713f12",
            activebackground="#854d0e",
            command=self.show_hint,
            **button_style,
        ).grid(row=0, column=2, padx=5)
        tk.Button(
            button_frame,
            text="🎒 Inventory",
            bg="#1e3a5f",
            activebackground="#1d4ed8",
            command=self.show_inventory,
            **button_style,
        ).grid(row=0, column=3, padx=5)

        button_frame_2 = tk.Frame(self.root, bg="#050a0e")
        button_frame_2.pack(pady=4)

        tk.Button(
            button_frame_2,
            text="💾 Save",
            bg="#312e81",
            activebackground="#4338ca",
            command=self.save_progress,
            **button_style,
        ).grid(row=0, column=0, padx=5)
        tk.Button(
            button_frame_2,
            text="🏆 Scores",
            bg="#4c1d95",
            activebackground="#6d28d9",
            command=self.show_high_scores,
            **button_style,
        ).grid(row=0, column=1, padx=5)
        tk.Button(
            button_frame_2,
            text="📊 Report",
            bg="#1a2e1a",
            activebackground="#166534",
            command=self.show_report,
            **button_style,
        ).grid(row=0, column=2, padx=5)
        tk.Button(
            button_frame_2,
            text="🗑 Delete Save",
            bg="#450a0a",
            activebackground="#7f1d1d",
            command=self.delete_save,
            **button_style,
        ).grid(row=0, column=3, padx=5)
        tk.Button(
            button_frame_2,
            text="🔊 Sound",
            bg="#1c1c1c",
            activebackground="#334155",
            command=self.toggle_sound,
            **button_style,
        ).grid(row=0, column=4, padx=5)

        self.status_label = tk.Label(
            self.root,
            text="Press  ▶ Start Game  to enter the haunted house...",
            font=("Arial", 10, "italic"),
            fg="#64748b",
            bg="#050a0e",
        )
        self.status_label.pack(pady=6)

        self.animate_scene()
        self.schedule_ambient_sound()

    def schedule_ambient_sound(self):
        if self.timer_running and self.sound.enabled and not self.is_animating:
            random.choice([self.sound.ambient, self.sound.whisper, self.sound.ghost, self.sound.heart])()

        self.root.after(random.randint(6000, 12000), self.schedule_ambient_sound)

    def toggle_sound(self):
        self.sound.enabled = not self.sound.enabled
        state = "on" if self.sound.enabled else "off"
        self.status_label.config(text=f"Sound turned {state}.")

    def draw_loading_interface(self, text, progress):
        self.scene_canvas.delete("all")
        self.scene_canvas.create_rectangle(0, 0, self.scene_width, self.scene_height, fill="#020617", outline="")
        self.scene_canvas.create_text(
            self.scene_width // 2,
            120,
            text="HAUNTED HOUSE",
            fill="#dc2626",
            font=("Arial", 30, "bold"),
        )
        self.scene_canvas.create_text(
            self.scene_width // 2,
            165,
            text=text,
            fill="#e5e7eb",
            font=("Consolas", 13),
        )
        self.scene_canvas.create_rectangle(270, 205, 630, 230, outline="#475569", width=2)
        self.scene_canvas.create_rectangle(274, 209, 274 + int(352 * progress), 226, fill="#7f1d1d", outline="")
        for index in range(12):
            x = 150 + index * 55
            y = 60 + (index % 3) * 20
            self.scene_canvas.create_text(x, y, text="*", fill="#334155", font=("Arial", 12))

    def start_game(self):
        if self.is_animating:
            return

        name = simpledialog.askstring("Player Name", "Enter your name:")
        if name:
            self.player_name = name.strip()

        self.inventory = []
        self.score = 0
        self.room_index = 0
        self.time_left = 75
        self.timer_running = False
        self.attempts = []
        self.player_x = 305
        self.door_open = False
        self.door_unlocked = False
        self.is_animating = True
        self.lights_on = True
        self.lightning_flash = False
        self.jumpscare_active = False
        self.loading_step = 0
        self.story_text.delete("1.0", tk.END)
        self.info_label.config(text="")
        self.puzzle_label.config(text="")
        self.sound.heart()
        self.run_loading_screen()

    def run_loading_screen(self):
        messages = [
            "Lighting candles...",
            "Unlocking the front gate...",
            "Something is breathing behind you...",
            "Entering the haunted house...",
        ]
        progress = self.loading_step / 24
        message = messages[min(len(messages) - 1, self.loading_step // 6)]
        self.draw_loading_interface(message, progress)

        if self.loading_step < 24:
            self.loading_step += 1
            self.root.after(90, self.run_loading_screen)
            return

        self.is_animating = False
        self.timer_running = True
        self.show_story()
        self.generate_puzzle()
        self.update_timer()

    def move_player(self, direction):
        if not self.timer_running or self.is_animating or self.jumpscare_active:
            return

        self.player_x += direction * self.player_speed
        self.player_x = max(35, min(self.player_x, self.scene_width - 70))
        self.player_step += 1
        self.draw_scene()
        self.check_door_collision()

    def check_door_collision(self):
        if self.door_open and self.player_x >= 610:
            self.status_label.config(text="Press E to enter the room...")

    def try_enter_door(self):
        if not self.timer_running or self.is_animating or self.jumpscare_active:
            return

        if not self.door_open:
            self.status_label.config(text="The door is locked. Solve the puzzle first.")
            return

        if self.player_x < 610:
            self.status_label.config(text="Walk closer to the open door, then press E.")
            return

        self.finish_room_unlock()

    def draw_scene(self):
        self.scene_canvas.delete("all")

        room_colors = ["#111827", "#1f2937", "#2f2333", "#0f172a"]
        wall_color = "#64748b" if self.lightning_flash else room_colors[self.room_index]
        self.scene_canvas.create_rectangle(0, 0, self.scene_width, self.scene_height, fill=wall_color, outline="")

        self.draw_floor()
        self.draw_fog()
        self.draw_wall_details()
        self.draw_moon_and_sky()
        self.draw_bats()
        self.draw_house()
        self.draw_room_object()
        self.draw_common_spooky_props()
        self.draw_door()
        self.draw_puzzle_on_floor()
        self.draw_player()
        self.draw_ghost()
        self.draw_inventory_icons()

        self.scene_canvas.create_text(
            self.scene_width // 2,
            20,
            text=self.rooms[self.room_index],
            fill="#f8fafc",
            font=("Arial", 16, "bold"),
        )

        if self.lightning_flash:
            self.scene_canvas.create_rectangle(
                0,
                0,
                self.scene_width,
                self.scene_height,
                fill="white",
                stipple="gray50",
                outline="",
            )

        if self.jumpscare_active:
            self.draw_jumpscare_overlay()

    def draw_puzzle_on_floor(self):
        if self.current_puzzle is None or self.is_animating:
            return

        question = self.current_puzzle["question"]
        words = question.split()
        lines = []
        current_line = ""
        for word in words:
            if len(current_line + " " + word) > 32:
                lines.append(current_line)
                current_line = word
            else:
                current_line = f"{current_line} {word}".strip()
        if current_line:
            lines.append(current_line)

        x = 520
        y = 282
        self.scene_canvas.create_oval(360, 260, 745, 338, fill="#450a0a", outline="", stipple="gray50")
        self.scene_canvas.create_oval(405, 276, 790, 356, fill="#7f1d1d", outline="", stipple="gray75")
        self.scene_canvas.create_oval(330, 300, 500, 352, fill="#991b1b", outline="", stipple="gray75")

        for drip_x, drip_y in [(380, 330), (445, 342), (565, 335), (690, 330), (755, 345)]:
            self.scene_canvas.create_oval(drip_x, drip_y, drip_x + 18, drip_y + 8, fill="#7f1d1d", outline="")

        self.scene_canvas.create_text(
            x + 2,
            y + 2,
            text="READ THE BLOOD",
            fill="#020617",
            font=("Courier", 10, "bold"),
        )
        self.scene_canvas.create_text(
            x,
            y,
            text="READ THE BLOOD",
            fill="#fecaca",
            font=("Courier", 10, "bold"),
        )

        for index, line in enumerate(lines):
            self.scene_canvas.create_text(
                x,
                y + 24 + index * 16,
                text=line,
                fill="#f8fafc",
                font=("Courier", 10, "bold"),
            )

    def draw_jumpscare_overlay(self):
        pulse = 1 + 0.08 * math.sin(self.jumpscare_step)
        cx = self.scene_width // 2
        cy = self.scene_height // 2
        head_w = int(250 * pulse)
        head_h = int(290 * pulse)

        self.scene_canvas.create_rectangle(0, 0, self.scene_width, self.scene_height, fill="#000000", stipple="gray25", outline="")
        self.scene_canvas.create_oval(
            cx - head_w // 2,
            cy - head_h // 2,
            cx + head_w // 2,
            cy + head_h // 2,
            fill="#e5e7eb",
            outline="#ffffff",
            width=5,
        )
        self.scene_canvas.create_oval(cx - 78, cy - 58, cx - 25, cy - 5, fill="#7f1d1d", outline="#dc2626", width=4)
        self.scene_canvas.create_oval(cx + 25, cy - 58, cx + 78, cy - 5, fill="#7f1d1d", outline="#dc2626", width=4)
        self.scene_canvas.create_oval(cx - 15, cy + 30, cx + 15, cy + 98, fill="#020617", outline="#111827", width=3)
        self.scene_canvas.create_text(cx, cy + 145, text="SCREAM!", fill="#dc2626", font=("Arial", 34, "bold"))

    def draw_floor(self):
        self.scene_canvas.create_polygon(0, 235, self.scene_width, 235, self.scene_width, self.scene_height, 0, self.scene_height, fill="#101827", outline="")
        self.scene_canvas.create_line(0, 235, self.scene_width, 235, fill="#475569", width=3)

        for y in [250, 275, 305, 330]:
            self.scene_canvas.create_line(0, y, self.scene_width, y + 20, fill="#050a0e", width=1)

        for x in range(40, self.scene_width, 95):
            self.scene_canvas.create_line(x, 235, x - 35, self.scene_height, fill="#050a0e", width=1)

    def draw_fog(self):
        for index in range(4):
            x = int((self.fog_offset * (index + 1) + index * 230) % (self.scene_width + 260)) - 160
            y = 235 + index * 15
            self.scene_canvas.create_oval(x, y, x + 360, y + 55, fill="#1e293b", outline="", stipple="gray50")

    def draw_wall_details(self):
        cracks = [
            [(35, 90), (60, 104), (52, 122), (76, 138)],
            [(790, 95), (760, 116), (772, 136), (740, 158)],
            [(405, 45), (390, 62), (410, 76), (398, 95)],
        ]

        for crack in cracks:
            for index in range(len(crack) - 1):
                self.scene_canvas.create_line(*crack[index], *crack[index + 1], fill="#020617", width=2)

        self.scene_canvas.create_arc(35, 42, 105, 112, start=0, extent=90, outline="#94a3b8", width=1)
        self.scene_canvas.create_arc(45, 52, 95, 102, start=0, extent=90, outline="#94a3b8", width=1)
        self.scene_canvas.create_line(35, 42, 93, 100, fill="#94a3b8", width=1)
        self.scene_canvas.create_line(105, 42, 93, 100, fill="#94a3b8", width=1)

    def draw_moon_and_sky(self):
        self.scene_canvas.create_oval(690, 25, 755, 90, fill="#f8fafc", outline="#f8fafc")
        self.scene_canvas.create_oval(670, 20, 735, 85, fill="#111827", outline="#111827")

        for x, y in [(55, 30), (135, 70), (250, 35), (600, 65), (785, 45), (330, 52)]:
            self.scene_canvas.create_text(x, y, text="*", fill="#facc15", font=("Arial", 14, "bold"))

    def draw_bats(self):
        wing = 5 * math.sin(self.bat_wing)
        bats = [(650, 88, 1.0), (805, 115, 0.8), (590, 38, 0.7), (760, 155, 0.65)]
        for x, y, scale in bats:
            size = int(20 * scale)
            self.scene_canvas.create_arc(x - size, y - wing, x, y + size, start=10, extent=160, outline="#020617", width=3)
            self.scene_canvas.create_arc(x, y + wing, x + size, y + size, start=10, extent=160, outline="#020617", width=3)
            self.scene_canvas.create_oval(x - 3, y + 6, x + 3, y + 12, fill="#020617", outline="#020617")

    def draw_common_spooky_props(self):
        self.draw_candle(205, 220)
        self.draw_candle(585, 222)
        self.draw_fire(790, 245)
        self.draw_skull(805, 285)

    def draw_candle(self, x, y):
        flame_shift = random.randint(-2, 2)
        flame_color = "#facc15" if self.lights_on else "#dc2626"
        self.scene_canvas.create_rectangle(x - 5, y, x + 5, y + 28, fill="#e5e7eb", outline="#9ca3af")
        self.scene_canvas.create_line(x - 5, y + 10, x + 5, y + 14, fill="#9ca3af")
        self.scene_canvas.create_oval(x - 22, y - 28, x + 22, y + 22, fill="#f59e0b", outline="", stipple="gray25")
        self.scene_canvas.create_polygon(
            x,
            y - 30,
            x - 8 + flame_shift,
            y - 8,
            x + 8 + flame_shift,
            y - 8,
            fill="#dc2626",
            outline="#f97316",
        )
        self.scene_canvas.create_polygon(x, y - 22, x - 4 + flame_shift, y - 8, x + 4 + flame_shift, y - 8, fill=flame_color, outline="")

    def draw_fire(self, x, y):
        self.scene_canvas.create_rectangle(x - 35, y + 28, x + 35, y + 38, fill="#422006", outline="#78350f")
        for offset, color in [(-16, "#dc2626"), (0, "#f97316"), (15, "#facc15")]:
            wiggle = random.randint(-4, 4)
            self.scene_canvas.create_polygon(
                x + offset,
                y - 38,
                x + offset - 18 + wiggle,
                y + 28,
                x + offset + 18 + wiggle,
                y + 28,
                fill=color,
                outline="",
            )

    def draw_skull(self, x, y):
        self.scene_canvas.create_oval(x - 22, y - 26, x + 22, y + 18, fill="#d1d5db", outline="#6b7280", width=2)
        self.scene_canvas.create_rectangle(x - 14, y + 6, x + 14, y + 28, fill="#d1d5db", outline="#6b7280")
        self.scene_canvas.create_oval(x - 14, y - 10, x - 4, y + 1, fill="#111827", outline="")
        self.scene_canvas.create_oval(x + 4, y - 10, x + 14, y + 1, fill="#111827", outline="")
        self.scene_canvas.create_polygon(x, y, x - 5, y + 9, x + 5, y + 9, fill="#111827", outline="")
        for tooth_x in [-10, -4, 2, 8]:
            self.scene_canvas.create_line(x + tooth_x, y + 10, x + tooth_x, y + 26, fill="#6b7280")

    def draw_house(self):
        self.scene_canvas.create_rectangle(250, 78, 570, 230, fill="#374151", outline="#9ca3af", width=3)
        self.scene_canvas.create_polygon(225, 82, 410, 25, 595, 82, fill="#1f2937", outline="#9ca3af", width=3)

        window_color = "#fde68a" if self.lights_on else "#111827"
        glow_color = "#f59e0b" if self.lights_on else "#020617"
        self.scene_canvas.create_oval(268, 88, 372, 168, fill=glow_color, outline="", stipple="gray25")
        self.scene_canvas.create_oval(448, 88, 552, 168, fill=glow_color, outline="", stipple="gray25")

        for x in [290, 470]:
            self.scene_canvas.create_rectangle(x, 105, x + 60, 150, fill=window_color, outline="#111827", width=3)
            self.scene_canvas.create_line(x + 30, 105, x + 30, 150, fill="#111827", width=2)
            self.scene_canvas.create_line(x, 127, x + 60, 127, fill="#111827", width=2)

        self.scene_canvas.create_rectangle(380, 145, 440, 230, fill="#111827", outline="#9ca3af", width=3)
        self.scene_canvas.create_oval(427, 176, 435, 184, fill="#facc15", outline="#facc15")

    def draw_door(self):
        if self.door_open:
            door_text = "ENTER"
        elif self.room_index == len(self.rooms) - 1:
            door_text = "EXIT"
        else:
            door_text = "LOCKED"
        door_color = "#7f1d1d" if self.room_index == len(self.rooms) - 1 else "#4b5563"

        self.scene_canvas.create_oval(585, 222, 765, 262, fill="#020617", outline="", stipple="gray50")
        self.scene_canvas.create_rectangle(610, 110, 735, 250, fill="#020617", outline="#e5e7eb", width=3)

        if self.door_open:
            self.scene_canvas.create_polygon(610, 110, 668, 138, 668, 250, 610, 250, fill=door_color, outline="#e5e7eb", width=3)
            self.scene_canvas.create_polygon(668, 138, 735, 110, 735, 250, 668, 250, fill="#020617", outline="")
            self.scene_canvas.create_text(672, 178, text="GO!", fill="#facc15", font=("Arial", 15, "bold"))
        else:
            self.scene_canvas.create_rectangle(610, 110, 735, 250, fill=door_color, outline="#e5e7eb", width=3)
            self.scene_canvas.create_line(630, 125, 715, 125, fill="#111827", width=2)
            self.scene_canvas.create_line(630, 225, 715, 225, fill="#111827", width=2)
            self.scene_canvas.create_oval(713, 178, 723, 188, fill="#facc15", outline="#facc15")

        self.scene_canvas.create_text(672, 96, text=door_text, fill="#facc15", font=("Arial", 12, "bold"))

    def draw_player(self):
        x = self.player_x
        y = 260
        leg_offset = 5 if self.player_step % 2 == 0 else -5

        self.scene_canvas.create_oval(x - 18, y + 35, x + 48, y + 52, fill="#020617", outline="", stipple="gray50")
        self.scene_canvas.create_oval(x + 5, y - 64, x + 22, y - 45, fill="#111827", outline="#111827")
        self.scene_canvas.create_rectangle(x - 2, y - 50, x + 28, y - 43, fill="#111827", outline="#111827")
        self.scene_canvas.create_oval(x, y - 45, x + 26, y - 19, fill="#fef3c7", outline="#111827", width=2)
        self.scene_canvas.create_oval(x + 7, y - 35, x + 11, y - 31, fill="#111827", outline="")
        self.scene_canvas.create_oval(x + 16, y - 35, x + 20, y - 31, fill="#111827", outline="")
        self.scene_canvas.create_oval(x + 10, y - 28, x + 17, y - 21, fill="#7f1d1d", outline="")
        self.scene_canvas.create_rectangle(x + 5, y - 20, x + 21, y + 18, fill="#2563eb", outline="#111827", width=2)
        self.scene_canvas.create_line(x + 5, y - 8, x - 8, y + 6, fill="#fef3c7", width=4)
        self.scene_canvas.create_line(x + 21, y - 8, x + 35, y + 5, fill="#fef3c7", width=4)
        self.scene_canvas.create_line(x + 9, y + 18, x + leg_offset, y + 43, fill="#111827", width=4)
        self.scene_canvas.create_line(x + 18, y + 18, x + 25 - leg_offset, y + 43, fill="#111827", width=4)
        self.scene_canvas.create_text(x + 13, y - 76, text=self.player_name, fill="white", font=("Arial", 9, "bold"))

    def draw_room_object(self):
        if self.room_index == 0:
            self.scene_canvas.create_rectangle(70, 190, 165, 215, fill="#78350f", outline="#fbbf24", width=2)
            self.scene_canvas.create_rectangle(85, 215, 95, 280, fill="#78350f")
            self.scene_canvas.create_rectangle(140, 215, 150, 280, fill="#78350f")
            self.scene_canvas.create_oval(104, 172, 132, 200, fill="#fef3c7", outline="#f59e0b")
            self.scene_canvas.create_polygon(112, 172, 124, 172, 118, 150, fill="#f97316", outline="#facc15")
            self.draw_skull(155, 180)
            self.scene_canvas.create_text(118, 300, text="old table", fill="#d1d5db", font=("Arial", 10))
        elif self.room_index == 1:
            self.scene_canvas.create_oval(65, 85, 175, 220, fill="#cbd5e1", outline="#f8fafc", width=4)
            self.scene_canvas.create_oval(82, 105, 160, 200, fill="#93c5fd", outline="", stipple="gray50")
            self.scene_canvas.create_line(95, 105, 150, 205, fill="#334155", width=3)
            self.scene_canvas.create_line(145, 100, 105, 210, fill="#334155", width=2)
            self.scene_canvas.create_text(120, 245, text="broken mirror", fill="#d1d5db", font=("Arial", 10))
        elif self.room_index == 2:
            self.scene_canvas.create_rectangle(55, 80, 185, 260, fill="#422006", outline="#fbbf24", width=2)
            for y in [105, 130, 155, 180, 215, 240]:
                self.scene_canvas.create_line(60, y, 180, y, fill="#fbbf24", width=2)
            for x, color in [(70, "#ef4444"), (92, "#22c55e"), (120, "#3b82f6"), (150, "#eab308")]:
                self.scene_canvas.create_rectangle(x, 86, x + 12, 104, fill=color, outline=color)
            self.scene_canvas.create_text(120, 280, text="library", fill="#d1d5db", font=("Arial", 10))
        else:
            self.scene_canvas.create_rectangle(80, 150, 155, 260, fill="#020617", outline="#94a3b8", width=3)
            self.scene_canvas.create_line(80, 150, 118, 105, fill="#94a3b8", width=3)
            self.scene_canvas.create_line(155, 150, 118, 105, fill="#94a3b8", width=3)
            self.scene_canvas.create_line(92, 165, 145, 250, fill="#dc2626", width=2)
            self.draw_skeleton(210, 245)
            self.scene_canvas.create_text(118, 135, text="basement", fill="#d1d5db", font=("Arial", 10))

    def draw_skeleton(self, x, y):
        self.draw_skull(x, y - 58)
        self.scene_canvas.create_line(x, y - 28, x, y + 35, fill="#d1d5db", width=4)
        for rib_y in [y - 12, y, y + 12]:
            self.scene_canvas.create_arc(x - 22, rib_y - 12, x + 2, rib_y + 12, start=90, extent=180, outline="#d1d5db", width=2)
            self.scene_canvas.create_arc(x - 2, rib_y - 12, x + 22, rib_y + 12, start=270, extent=180, outline="#d1d5db", width=2)
        self.scene_canvas.create_line(x, y - 18, x - 28, y + 18, fill="#d1d5db", width=3)
        self.scene_canvas.create_line(x, y - 18, x + 28, y + 18, fill="#d1d5db", width=3)
        self.scene_canvas.create_line(x, y + 35, x - 22, y + 78, fill="#d1d5db", width=3)
        self.scene_canvas.create_line(x, y + 35, x + 22, y + 78, fill="#d1d5db", width=3)

    def draw_ghost(self):
        x = self.ghost_x
        y = 110 + int(5 * math.sin(self.ghost_float))
        self.scene_canvas.create_oval(x - 10, y - 8, x + 85, y + 100, fill="#e2e8f0", outline="", stipple="gray25")
        self.scene_canvas.create_oval(x, y, x + 70, y + 75, fill="#f8fafc", outline="#e2e8f0")
        self.scene_canvas.create_rectangle(x, y + 38, x + 70, y + 75, fill="#f8fafc", outline="#f8fafc")
        self.scene_canvas.create_oval(x + 12, y + 62, x + 30, y + 88, fill="#f8fafc", outline="#f8fafc")
        self.scene_canvas.create_oval(x + 40, y + 62, x + 58, y + 88, fill="#f8fafc", outline="#f8fafc")
        self.scene_canvas.create_oval(x + 18, y + 23, x + 30, y + 35, fill="#7f1d1d", outline="")
        self.scene_canvas.create_oval(x + 42, y + 23, x + 54, y + 35, fill="#7f1d1d", outline="")
        self.scene_canvas.create_oval(x + 32, y + 44, x + 43, y + 58, fill="#111827", outline="")

    def draw_inventory_icons(self):
        start_x = 16
        y = 315
        self.scene_canvas.create_rectangle(8, 284, 270, 336, fill="#020617", outline="#475569")
        self.scene_canvas.create_text(64, 298, text="Inventory", fill="#e5e7eb", font=("Arial", 10, "bold"))

        for index, _ in enumerate(self.inventory[:6]):
            x = start_x + index * 42
            self.scene_canvas.create_oval(x, y - 10, x + 18, y + 8, outline="#facc15", width=3)
            self.scene_canvas.create_line(x + 18, y, x + 36, y, fill="#facc15", width=3)
            self.scene_canvas.create_line(x + 28, y, x + 28, y + 8, fill="#facc15", width=3)
            self.scene_canvas.create_line(x + 35, y, x + 35, y + 8, fill="#facc15", width=3)

    def animate_scene(self):
        if self.timer_running and not self.is_animating:
            self.ghost_float += 0.12
            self.bat_wing += 0.25
            self.fog_offset = (self.fog_offset + 1.2) % (self.scene_width + 260)

            if random.randint(1, 4) == 1:
                self.lights_on = not self.lights_on
                if random.randint(1, 3) == 1:
                    self.sound.crackle()

            self.lightning_flash = random.randint(1, 90) == 1
            if self.lightning_flash:
                self.sound.jump()

            self.ghost_x += self.ghost_direction * 3
            if self.ghost_x > 180 or self.ghost_x < 80:
                self.ghost_direction *= -1

            self.draw_scene()
            self.lightning_flash = False

        self.root.after(120, self.animate_scene)

    def show_story(self):
        self.story_text.delete("1.0", tk.END)
        self.story_text.insert(tk.END, self.story_parts[self.room_index])
        self.info_label.config(
            text=f"Room: {self.rooms[self.room_index]} | Score: {self.score} | Time: {self.time_left}s"
        )
        self.draw_scene()

    def generate_puzzle(self):
        room_riddles = self.riddles.get(str(self.room_index), [])
        if room_riddles:
            selected = random.choice(room_riddles)
            self.current_puzzle = {
                "question": selected.get("question", "What am I?"),
                "answer": str(selected.get("answer", "")),
                "hint": selected.get("hint", "Think carefully."),
            }
        else:
            self.current_puzzle = {
                "question": "The room is silent. Answer with: ghost",
                "answer": "ghost",
                "hint": "The house is haunted.",
            }

        self.puzzle_label.config(text=self.current_puzzle["question"])
        self.answer_entry.delete(0, tk.END)
        self.draw_scene()

    def check_answer(self):
        if self.is_animating:
            return

        if self.current_puzzle is None:
            messagebox.showwarning("No Puzzle", "Start the game first.")
            return

        user_answer = self.answer_entry.get().strip().lower()
        correct_answer = self.current_puzzle["answer"].strip().lower()
        is_correct = user_answer == correct_answer

        self.attempts.append(
            {
                "room": self.rooms[self.room_index],
                "answer": user_answer,
                "correct": is_correct,
                "score_after_attempt": self.score,
            }
        )

        if is_correct:
            self.score += 10
            item = f"Key Fragment {self.room_index + 1}"
            self.inventory.append(item)
            self.sound.key()
            self.animate_room_unlock(item)
        else:
            self.score = max(0, self.score - 2)
            self.sound.jump()
            self.flash_wrong_answer()
            messagebox.showerror("Wrong", "The house grows colder. Something behind you breathes...")
            self.show_story()

    def animate_room_unlock(self, item):
        self.is_animating = False
        self.door_open = True
        self.door_unlocked = True
        self.sound.creak()
        self.status_label.config(text=f"You found {item}. Door unlocked. Move with A/D or arrows, then press E at the door.")
        self.draw_scene()

    def walk_to_door(self):
        if self.player_x < 650:
            self.player_x += 12
            self.player_step += 1
            self.draw_scene()
            self.root.after(80, self.walk_to_door)
            return

        self.root.after(250, self.finish_room_unlock)

    def finish_room_unlock(self):
        self.is_animating = True
        self.player_x = 305
        self.door_open = False
        self.door_unlocked = False
        self.next_room_index = self.room_index + 1
        self.transition_step = 0
        self.run_room_transition()

    def run_room_transition(self):
        progress = self.transition_step / 18
        self.draw_scene()
        self.scene_canvas.create_rectangle(
            0,
            0,
            self.scene_width,
            self.scene_height,
            fill="#020617",
            stipple="gray50",
            outline="",
        )
        radius = int(40 + progress * 520)
        self.scene_canvas.create_oval(
            self.scene_width // 2 - radius,
            self.scene_height // 2 - radius,
            self.scene_width // 2 + radius,
            self.scene_height // 2 + radius,
            outline="#7f1d1d",
            width=5,
        )
        self.scene_canvas.create_text(
            self.scene_width // 2,
            self.scene_height // 2,
            text="Entering the next room...",
            fill="#f8fafc",
            font=("Consolas", 18, "bold"),
        )

        if self.transition_step < 18:
            self.transition_step += 1
            self.root.after(70, self.run_room_transition)
            return

        self.is_animating = False
        self.unlock_next_room()

    def start_jumpscare(self):
        if not self.timer_running or self.is_animating:
            return

        self.jumpscare_active = True
        self.jumpscare_step = 0
        self.sound.jump()
        self.root.after(120, self.sound.ghost)
        self.animate_jumpscare()

    def animate_jumpscare(self):
        if not self.jumpscare_active:
            return

        self.jumpscare_step += 1
        self.draw_scene()

        if self.jumpscare_step < 14:
            self.root.after(55, self.animate_jumpscare)
            return

        self.jumpscare_active = False
        self.draw_scene()
        self.status_label.config(text="The ghost vanished. Keep moving...")

    def flash_wrong_answer(self):
        self.scene_canvas.create_rectangle(
            0,
            0,
            self.scene_width,
            self.scene_height,
            fill="#7f1d1d",
            stipple="gray50",
            outline="",
        )
        self.scene_canvas.create_text(
            self.scene_width // 2,
            self.scene_height // 2,
            text="WRONG ANSWER",
            fill="white",
            font=("Arial", 28, "bold"),
        )
        self.root.after(400, self.draw_scene)

    def unlock_next_room(self):
        if self.room_index == len(self.rooms) - 1:
            self.timer_running = False
            self.is_animating = False
            self.inventory.append("Main Door Key")
            self.draw_scene()
            self.save_progress(show_message=False)
            self.sound.victory()
            messagebox.showinfo("You Escaped", f"Congratulations {self.player_name}! Final score: {self.score}")
            return

        self.room_index += 1
        self.time_left += 20
        self.player_x = 305
        self.door_open = False
        self.door_unlocked = False
        self.db.update_progress(self.player_name, self.rooms[self.room_index])
        self.sound.ghost()
        self.show_story()
        self.generate_puzzle()
        self.root.after(450, self.start_jumpscare)

    def show_hint(self):
        if self.current_puzzle is None:
            return

        self.score = max(0, self.score - 1)
        self.sound.whisper()
        messagebox.showinfo("Hint", self.current_puzzle["hint"])
        self.show_story()

    def show_inventory(self):
        if not self.inventory:
            messagebox.showinfo("Inventory", "Your inventory is empty.")
        else:
            messagebox.showinfo("Inventory", "\n".join(self.inventory))

    def update_timer(self):
        if not self.timer_running:
            return

        self.info_label.config(
            text=f"Room: {self.rooms[self.room_index]} | Score: {self.score} | Time: {self.time_left}s"
        )

        if self.time_left <= 0:
            self.timer_running = False
            self.sound.jump()
            messagebox.showerror("Time Over", "The haunted house trapped you!")
            return

        if self.time_left == 20:
            self.sound.heart()

        self.time_left -= 1
        self.root.after(1000, self.update_timer)

    def save_progress(self, show_message=True):
        save_place = self.db.create_or_update_player(
            self.player_name,
            self.score,
            self.rooms[self.room_index],
            self.inventory,
        )

        if show_message:
            if save_place == "mongodb":
                messagebox.showinfo("Saved", "Progress saved in MongoDB and local backup.")
            else:
                messagebox.showinfo("Saved Locally", f"MongoDB is offline, so progress was saved in {LOCAL_SAVE_FILE}.")

    def show_high_scores(self):
        scores = self.db.read_high_scores()
        if not scores:
            messagebox.showinfo("High Scores", "No scores found yet.")
            return

        text = ""
        for player in scores:
            text += f"{player['name']} - {player['score']} points - {player['room']}\n"

        messagebox.showinfo("High Scores", text)

    def delete_save(self):
        deleted = self.db.delete_player(self.player_name)
        if deleted:
            messagebox.showinfo("Deleted", f"Save deleted for {self.player_name}.")
        else:
            messagebox.showwarning("No Save", "No save was found for this player.")

    def show_report(self):
        if not self.attempts:
            messagebox.showwarning("No Data", "Play at least one puzzle before opening the report.")
            return

        report = pd.DataFrame(self.attempts)
        total_attempts = len(report)
        correct_count = int(report["correct"].sum())
        wrong_count = total_attempts - correct_count

        print("\nGame Report")
        print(report)
        print(f"Accuracy: {(correct_count / total_attempts) * 100:.2f}%")

        labels = ["Correct", "Wrong"]
        values = [correct_count, wrong_count]

        plt.figure(figsize=(6, 4))
        plt.bar(labels, values, color=["green", "red"])
        plt.title("Puzzle Performance Report")
        plt.xlabel("Attempt Type")
        plt.ylabel("Number of Attempts")
        plt.tight_layout()
        plt.show()
