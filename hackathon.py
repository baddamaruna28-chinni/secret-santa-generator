import json
import math
import os
import random
import smtplib
import tkinter as tk
from email.message import EmailMessage
from tkinter import filedialog, messagebox, ttk


class AnimatedSecretSantaApp:

    def __init__(self, root):
        self.root = root
        self.root.title("✨ Animated Secret Santa Studio ✨")
        self.root.geometry("640x790")
        self.root.configure(bg="#0b1d16")
        self.root.resizable(False, False)

        # Data state
        self.participants = []  # [{"name": str, "email": str}]
        self.exclusions = []  # [(person_a, person_b, bidirectional)]
        self.matches = {}
        self.is_animating = False

        # Roulette & gift-pop animation state
        self.anim_step_count = 0
        self.anim_max_steps = 45
        self.gift_pop_frame = 0
        self.gift_pop_total = 28
        self.pulse_phase = 0.0
        self.shimmer_x = 0.0

        # Particles & decorative elements
        self.snowflakes = []
        self.string_lights = []
        self.confetti = []
        self.gift_parts = []

        self.setup_styles()
        self.setup_ui()
        self.init_string_lights(count=18)
        self.init_snowflakes(count=42)
        self.loop_background_animation()

    def setup_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Santa.TNotebook",
            background="#0b1d16",
            borderwidth=0,
            tabmargins=[4, 4, 4, 0],
        )
        style.configure(
            "Santa.TNotebook.Tab",
            background="#163628",
            foreground="#c8e6c9",
            padding=[14, 7],
            font=("Helvetica", 10, "bold"),
            borderwidth=0,
        )
        style.map(
            "Santa.TNotebook.Tab",
            background=[("selected", "#c62828")],
            foreground=[("selected", "#ffffff")],
        )

    def make_hover_button(
        self,
        parent,
        text,
        bg,
        hover_bg,
        command,
        fg="white",
        font=("Helvetica", 9, "bold"),
        padx=11,
        pady=5,
    ):
        btn = tk.Button(
            parent,
            text=text,
            font=font,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=fg,
            bd=0,
            relief=tk.FLAT,
            padx=padx,
            pady=pady,
            cursor="hand2",
            command=command,
        )
        btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    def setup_ui(self):
        # --- Animated Header Canvas (String Lights + Snow + Shimmering Title) ---
        self.header_canvas = tk.Canvas(
            self.root,
            width=640,
            height=124,
            bg="#091711",
            highlightthickness=0,
        )
        self.header_canvas.pack(fill=tk.X)

        self.header_canvas.create_line(
            0, 122, 640, 122, fill="#d4af37", width=2
        )
        self.title_id = self.header_canvas.create_text(
            320,
            52,
            text="🎅 SECRET SANTA ANIMATED STUDIO 🎄",
            font=("Helvetica", 18, "bold"),
            fill="#ffffff",
        )
        self.subtitle_id = self.header_canvas.create_text(
            320,
            82,
            text="Twinkling Lights • Snowfall • Gift Pop • Roulette Draw • JSON & SMTP",
            font=("Helvetica", 9, "bold"),
            fill="#a5d6a7",
        )

        # --- Action Toolbar (JSON + Clear All) ---
        toolbar = tk.Frame(self.root, bg="#0b1d16")
        toolbar.pack(fill=tk.X, padx=18, pady=(8, 4))

        self.make_hover_button(
            toolbar,
            "📂 Load JSON",
            "#1565c0",
            "#1976d2",
            self.load_from_json,
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.make_hover_button(
            toolbar,
            "💾 Save JSON",
            "#00695c",
            "#00897b",
            self.save_to_json,
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.make_hover_button(
            toolbar,
            "🗑️ Clear All",
            "#8e0000",
            "#c62828",
            self.clear_all,
        ).pack(side=tk.LEFT)

        self.json_status_label = tk.Label(
            toolbar,
            text="No JSON loaded",
            font=("Helvetica", 9, "italic"),
            bg="#0b1d16",
            fg="#81c784",
        )
        self.json_status_label.pack(side=tk.RIGHT)

        # --- Notebook Tabs ---
        self.notebook = ttk.Notebook(self.root, style="Santa.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=18, pady=(4, 6))

        self.tab_setup = tk.Frame(self.notebook, bg="#11291f")
        self.tab_delivery = tk.Frame(self.notebook, bg="#11291f")
        self.notebook.add(self.tab_setup, text=" 🎁 Participants & Rules ")
        self.notebook.add(self.tab_delivery, text=" 📧 SMTP & Export ")

        self.build_setup_tab()
        self.build_delivery_tab()

        # --- Animated Roulette, Gift-Pop & Progress Stage Canvas ---
        self.stage_canvas = tk.Canvas(
            self.root,
            width=604,
            height=134,
            bg="#07130e",
            highlightthickness=2,
            highlightbackground="#d4af37",
        )
        self.stage_canvas.pack(padx=18, pady=(4, 6))

        self.stage_banner = self.stage_canvas.create_text(
            302,
            14,
            text="✨ ROULETTE & GIFT STUDIO STAGE ✨",
            font=("Helvetica", 9, "bold"),
            fill="#a5d6a7",
        )

        # Left & right animated cards + center arrow
        self.left_card = self.stage_canvas.create_rectangle(
            24,
            28,
            248,
            96,
            fill="#132e22",
            outline="#ffd54f",
            width=2,
        )
        self.right_card = self.stage_canvas.create_rectangle(
            356,
            28,
            580,
            96,
            fill="#132e22",
            outline="#ef5350",
            width=2,
        )
        self.arrow_text = self.stage_canvas.create_text(
            302,
            62,
            text="➔",
            font=("Helvetica", 22, "bold"),
            fill="#ffd54f",
        )
        self.left_text = self.stage_canvas.create_text(
            136,
            62,
            text="🎁 GIVER",
            font=("Helvetica", 12, "bold"),
            fill="#ffffff",
        )
        self.right_text = self.stage_canvas.create_text(
            468,
            62,
            text="🎄 RECEIVER",
            font=("Helvetica", 12, "bold"),
            fill="#ffd54f",
        )

        # Sweeping shimmer bar across the stage
        self.shimmer_bar = self.stage_canvas.create_rectangle(
            0, 28, 36, 96, fill="#ffd54f", stipple="gray25", outline=""
        )

        # Animated progress track along the bottom of stage_canvas
        self.stage_canvas.create_rectangle(
            24, 108, 580, 118, fill="#10251c", outline="#2e5a44", width=1
        )
        self.progress_bar = self.stage_canvas.create_rectangle(
            24, 108, 24, 118, fill="#4caf50", outline=""
        )

        # --- Primary Animated Draw Button ---
        self.draw_btn = tk.Button(
            self.root,
            text="🎄 SPIN, POP & SEND MATCHES 🎄",
            font=("Helvetica", 13, "bold"),
            bg="#c62828",
            fg="white",
            activebackground="#8e0000",
            activeforeground="white",
            bd=0,
            padx=24,
            pady=11,
            cursor="hand2",
            command=self.start_draw,
        )
        self.draw_btn.pack(pady=(2, 12))
        self.draw_btn.bind(
            "<Enter>",
            lambda e: self.draw_btn.config(bg="#e53935")
            if not self.is_animating
            else None,
        )
        self.draw_btn.bind(
            "<Leave>",
            lambda e: self.draw_btn.config(bg="#c62828")
            if not self.is_animating
            else None,
        )

    def build_setup_tab(self):
        p_box = tk.LabelFrame(
            self.tab_setup,
            text=" Participants ",
            font=("Helvetica", 10, "bold"),
            bg="#11291f",
            fg="#ffd54f",
            bd=1,
            relief=tk.GROOVE,
            padx=10,
            pady=8,
        )
        p_box.pack(fill=tk.X, padx=10, pady=(8, 6))

        row1 = tk.Frame(p_box, bg="#11291f")
        row1.pack(fill=tk.X)

        tk.Label(
            row1,
            text="Name:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).pack(side=tk.LEFT, padx=(0, 4))

        self.name_entry = tk.Entry(
            row1, font=("Helvetica", 10), width=15, bd=0
        )
        self.name_entry.pack(side=tk.LEFT, ipady=4, padx=(0, 8))
        self.name_entry.bind("<Return>", lambda e: self.email_entry.focus())
        self.name_entry.focus()

        tk.Label(
            row1,
            text="Email:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).pack(side=tk.LEFT, padx=(0, 4))

        self.email_entry = tk.Entry(
            row1, font=("Helvetica", 10), width=22, bd=0
        )
        self.email_entry.pack(side=tk.LEFT, ipady=4, padx=(0, 8))
        self.email_entry.bind("<Return>", lambda e: self.add_participant())

        self.make_hover_button(
            row1, "Add +", "#2e7d32", "#43a047", self.add_participant
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.make_hover_button(
            row1, "Remove", "#37474f", "#546e7a", self.remove_participant
        ).pack(side=tk.LEFT)

        list_wrap = tk.Frame(p_box, bg="#11291f")
        list_wrap.pack(fill=tk.X, pady=(6, 0))

        p_scroll = tk.Scrollbar(list_wrap)
        p_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            list_wrap,
            font=("Helvetica", 10),
            height=4,
            bg="#f8f9fa",
            fg="#212529",
            selectbackground="#c62828",
            bd=0,
            yscrollcommand=p_scroll.set,
        )
        self.listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        p_scroll.config(command=self.listbox.yview)

        e_box = tk.LabelFrame(
            self.tab_setup,
            text=" Couple / Pair Exclusions ",
            font=("Helvetica", 10, "bold"),
            bg="#11291f",
            fg="#ffd54f",
            bd=1,
            relief=tk.GROOVE,
            padx=10,
            pady=8,
        )
        e_box.pack(fill=tk.X, padx=10, pady=(2, 8))

        r_row = tk.Frame(e_box, bg="#11291f")
        r_row.pack(fill=tk.X)

        self.person_a_var = tk.StringVar()
        self.person_b_var = tk.StringVar()
        self.both_ways_var = tk.BooleanVar(value=True)

        self.combo_a = ttk.Combobox(
            r_row,
            textvariable=self.person_a_var,
            state="readonly",
            width=15,
            font=("Helvetica", 10),
        )
        self.combo_a.pack(side=tk.LEFT, padx=(0, 6))

        tk.Label(
            r_row,
            text="X",
            font=("Helvetica", 11, "bold"),
            bg="#11291f",
            fg="#ef5350",
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.combo_b = ttk.Combobox(
            r_row,
            textvariable=self.person_b_var,
            state="readonly",
            width=15,
            font=("Helvetica", 10),
        )
        self.combo_b.pack(side=tk.LEFT, padx=(0, 8))

        self.make_hover_button(
            r_row, "Block Pair", "#ad1457", "#d81b60", self.add_exclusion
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.make_hover_button(
            r_row, "Delete Rule", "#37474f", "#546e7a", self.remove_exclusion
        ).pack(side=tk.LEFT)

        tk.Checkbutton(
            e_box,
            text="Block both directions (recommended for couples/households)",
            variable=self.both_ways_var,
            font=("Helvetica", 9),
            bg="#11291f",
            fg="#e8f5e9",
            selectcolor="#07130e",
            activebackground="#11291f",
            activeforeground="#e8f5e9",
        ).pack(anchor=tk.W, pady=(4, 4))

        e_wrap = tk.Frame(e_box, bg="#11291f")
        e_wrap.pack(fill=tk.X)

        e_scroll = tk.Scrollbar(e_wrap)
        e_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.excl_listbox = tk.Listbox(
            e_wrap,
            font=("Helvetica", 10),
            height=3,
            bg="#f8f9fa",
            fg="#212529",
            selectbackground="#ad1457",
            bd=0,
            yscrollcommand=e_scroll.set,
        )
        self.excl_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        e_scroll.config(command=self.excl_listbox.yview)

    def build_delivery_tab(self):
        s_box = tk.LabelFrame(
            self.tab_delivery,
            text=" SMTP Delivery & Backup Files ",
            font=("Helvetica", 10, "bold"),
            bg="#11291f",
            fg="#ffd54f",
            bd=1,
            relief=tk.GROOVE,
            padx=12,
            pady=10,
        )
        s_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        grid = tk.Frame(s_box, bg="#11291f")
        grid.pack(fill=tk.X)

        tk.Label(
            grid,
            text="SMTP Host:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).grid(row=0, column=0, sticky=tk.W, pady=5, padx=(0, 6))
        self.smtp_host_entry = tk.Entry(
            grid, font=("Helvetica", 10), width=24, bd=0
        )
        self.smtp_host_entry.insert(0, "smtp.gmail.com")
        self.smtp_host_entry.grid(
            row=0, column=1, sticky=tk.W, ipady=4, padx=(0, 14)
        )

        tk.Label(
            grid,
            text="Port:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).grid(row=0, column=2, sticky=tk.W, pady=5, padx=(0, 6))
        self.smtp_port_entry = tk.Entry(
            grid, font=("Helvetica", 10), width=8, bd=0
        )
        self.smtp_port_entry.insert(0, "587")
        self.smtp_port_entry.grid(row=0, column=3, sticky=tk.W, ipady=4)

        tk.Label(
            grid,
            text="Sender Email:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).grid(row=1, column=0, sticky=tk.W, pady=5, padx=(0, 6))
        self.sender_email_entry = tk.Entry(
            grid, font=("Helvetica", 10), width=24, bd=0
        )
        self.sender_email_entry.grid(
            row=1, column=1, sticky=tk.W, ipady=4, padx=(0, 14)
        )

        tk.Label(
            grid,
            text="App Password:",
            font=("Helvetica", 9, "bold"),
            bg="#11291f",
            fg="white",
        ).grid(row=1, column=2, sticky=tk.W, pady=5, padx=(0, 6))
        self.sender_pass_entry = tk.Entry(
            grid, font=("Helvetica", 10), width=18, bd=0, show="*"
        )
        self.sender_pass_entry.grid(row=1, column=3, sticky=tk.W, ipady=4)

        opt_row = tk.Frame(s_box, bg="#11291f")
        opt_row.pack(fill=tk.X, pady=(10, 6))

        self.save_files_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            opt_row,
            text="Save spoiler-free .txt files in Secret_Santa_Results/",
            variable=self.save_files_var,
            font=("Helvetica", 9),
            bg="#11291f",
            fg="#e8f5e9",
            selectcolor="#07130e",
            activebackground="#11291f",
            activeforeground="#e8f5e9",
        ).pack(side=tk.LEFT)

        self.make_hover_button(
            opt_row,
            "🔌 Test SMTP Connection",
            "#ef6c00",
            "#f57c00",
            self.test_smtp_connection,
        ).pack(side=tk.RIGHT)

        tk.Label(
            s_box,
            text="Tip: For Gmail with 2-Step Verification enabled, use a 16-character App Password.",
            font=("Helvetica", 9, "italic"),
            bg="#11291f",
            fg="#a5d6a7",
        ).pack(anchor=tk.W, pady=(6, 0))

    # --- String Lights, Snow, Shimmer & Confetti Animation ---
    def init_string_lights(self, count=18):
        bulb_colors = [
            ("#ff5252", "#7f0000"),
            ("#ffd740", "#6d4c00"),
            ("#40c4ff", "#004c70"),
            ("#69f0ae", "#005b2f"),
        ]
        self.header_canvas.create_line(
            12, 12, 628, 12, fill="#37474f", width=2
        )
        spacing = 616 / max(1, count - 1)
        for i in range(count):
            x = 12 + i * spacing
            y = 16 + 3 * math.sin(i * 0.9)
            bright, dim = bulb_colors[i % len(bulb_colors)]
            bulb_id = self.header_canvas.create_oval(
                x - 4, y - 4, x + 4, y + 4, fill=bright, outline="#102018"
            )
            self.string_lights.append(
                {
                    "id": bulb_id,
                    "bright": bright,
                    "dim": dim,
                    "phase_offset": i * 0.65,
                }
            )

    def init_snowflakes(self, count=42):
        colors = ["#ffffff", "#e3f2fd", "#fff9c4", "#c8e6c9"]
        for _ in range(count):
            x = random.uniform(0, 640)
            y = random.uniform(22, 120)
            r = random.uniform(1.5, 3.6)
            speed_y = random.uniform(0.5, 1.5)
            drift = random.uniform(-0.4, 0.4)
            color = random.choice(colors)
            oval_id = self.header_canvas.create_oval(
                x - r, y - r, x + r, y + r, fill=color, outline=""
            )
            self.snowflakes.append(
                {
                    "id": oval_id,
                    "x": x,
                    "y": y,
                    "r": r,
                    "vy": speed_y,
                    "vx": drift,
                }
            )

    def spawn_confetti(self, origin_x=302, origin_y=58, count=44):
        palette = ["#ffd54f", "#ef5350", "#4caf50", "#4fc3f7", "#f48fb1"]
        for _ in range(count):
            w = random.uniform(4, 8)
            h = random.uniform(3, 6)
            rect_id = self.stage_canvas.create_rectangle(
                origin_x,
                origin_y,
                origin_x + w,
                origin_y + h,
                fill=random.choice(palette),
                outline="",
            )
            self.confetti.append(
                {
                    "id": rect_id,
                    "x": origin_x + random.uniform(-18, 18),
                    "y": origin_y + random.uniform(-10, 10),
                    "w": w,
                    "h": h,
                    "vx": random.uniform(-4.5, 4.5),
                    "vy": random.uniform(-4.2, 2.2),
                    "life": 55,
                }
            )

    def clear_gift_box(self):
        for item_id in self.gift_parts:
            self.stage_canvas.delete(item_id)
        self.gift_parts.clear()

    def draw_gift_box(self, cx, cy, lid_lift=0.0):
        self.clear_gift_box()
        # Base box
        base = self.stage_canvas.create_rectangle(
            cx - 26,
            cy - 10,
            cx + 26,
            cy + 26,
            fill="#c62828",
            outline="#ffd54f",
            width=2,
        )
        # Vertical gold ribbon
        ribbon_v = self.stage_canvas.create_rectangle(
            cx - 5, cy - 10, cx + 5, cy + 26, fill="#ffd54f", outline=""
        )
        # Lid (lifts and tilts slightly as it pops)
        lid_y = cy - 18 - lid_lift
        lid = self.stage_canvas.create_rectangle(
            cx - 30,
            lid_y,
            cx + 30,
            lid_y + 10,
            fill="#e53935",
            outline="#ffd54f",
            width=2,
        )
        # Bow loops
        bow_l = self.stage_canvas.create_oval(
            cx - 14,
            lid_y - 10,
            cx,
            lid_y + 2,
            fill="#ffd54f",
            outline="",
        )
        bow_r = self.stage_canvas.create_oval(
            cx,
            lid_y - 10,
            cx + 14,
            lid_y + 2,
            fill="#ffd54f",
            outline="",
        )
        self.gift_parts = [base, ribbon_v, lid, bow_l, bow_r]

    def loop_background_animation(self):
        self.pulse_phase += 0.14

        # Twinkle holiday bulbs
        for bulb in self.string_lights:
            wave = math.sin(self.pulse_phase + bulb["phase_offset"])
            color = bulb["bright"] if wave > -0.15 else bulb["dim"]
            self.header_canvas.itemconfig(bulb["id"], fill=color)

        # Drift snowflakes
        for flake in self.snowflakes:
            flake["x"] += flake["vx"] + 0.25 * math.sin(
                self.pulse_phase + flake["y"] * 0.05
            )
            flake["y"] += flake["vy"]
            if flake["y"] > 120:
                flake["y"] = 22
                flake["x"] = random.uniform(0, 640)
            if flake["x"] < 0:
                flake["x"] = 640
            elif flake["x"] > 640:
                flake["x"] = 0
            r = flake["r"]
            self.header_canvas.coords(
                flake["id"],
                flake["x"] - r,
                flake["y"] - r,
                flake["x"] + r,
                flake["y"] + r,
            )

        # Gentle gold shimmer on title
        shimmer = "#ffd54f" if int(self.pulse_phase * 2) % 2 == 0 else "#ffffff"
        self.header_canvas.itemconfig(self.title_id, fill=shimmer)

        # Sweep highlight bar across stage
        self.shimmer_x = (self.shimmer_x + 9) % 640
        self.stage_canvas.coords(
            self.shimmer_bar, self.shimmer_x - 36, 28, self.shimmer_x, 96
        )

        # Animate confetti with gravity
        remaining = []
        for c in self.confetti:
            c["x"] += c["vx"]
            c["y"] += c["vy"]
            c["vy"] += 0.18
            c["life"] -= 1
            if c["life"] > 0 and c["y"] < 130:
                self.stage_canvas.coords(
                    c["id"], c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"]
                )
                remaining.append(c)
            else:
                self.stage_canvas.delete(c["id"])
        self.confetti = remaining

        self.root.after(40, self.loop_background_animation)

    # --- Data & UI Helpers ---
    def get_names(self):
        return [p["name"] for p in self.participants]

    def get_email_map(self):
        return {p["name"]: p["email"] for p in self.participants}

    def is_valid_email(self, email):
        return "@" in email and "." in email.split("@")[-1]

    def rebuild_participant_listbox(self):
        self.listbox.delete(0, tk.END)
        for p in self.participants:
            self.listbox.insert(tk.END, f" 🎄 {p['name']}  <{p['email']}>")

    def refresh_dropdowns(self):
        names = self.get_names()
        self.combo_a["values"] = names
        self.combo_b["values"] = names
        if self.person_a_var.get() not in names:
            self.person_a_var.set("")
        if self.person_b_var.get() not in names:
            self.person_b_var.set("")

    def rebuild_exclusion_listbox(self):
        self.excl_listbox.delete(0, tk.END)
        for a, b, bidir in self.exclusions:
            arrow = "↔" if bidir else "➔ (blocked)"
            self.excl_listbox.insert(tk.END, f" {a}  {arrow}  {b}")

    def clear_all(self):
        if self.is_animating:
            return
        if not self.participants and not self.exclusions:
            return
        if not messagebox.askyesno(
            "Clear All",
            "Clear all participants and exclusion rules from the workspace?",
        ):
            return
        self.participants.clear()
        self.exclusions.clear()
        self.rebuild_participant_listbox()
        self.rebuild_exclusion_listbox()
        self.refresh_dropdowns()
        self.clear_gift_box()
        self.stage_canvas.coords(self.progress_bar, 24, 108, 24, 118)
        self.json_status_label.config(text="Workspace cleared")
        self.stage_canvas.itemconfig(self.left_text, text="🎁 GIVER")
        self.stage_canvas.itemconfig(self.right_text, text="🎄 RECEIVER")
        self.stage_canvas.itemconfig(
            self.stage_banner, text="✨ WORKSPACE CLEARED ✨", fill="#ffd54f"
        )

    def save_to_json(self):
        if self.is_animating:
            return
        filepath = filedialog.asksaveasfilename(
            title="Save Secret Santa JSON",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
        )
        if not filepath:
            return
        payload = {
            "participants": self.participants,
            "exclusions": [
                {"person_a": a, "person_b": b, "bidirectional": bidir}
                for a, b, bidir in self.exclusions
            ],
        }
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except OSError as exc:
            messagebox.showerror("Save Error", f"Failed to save JSON:\n{exc}")
            return
        self.json_status_label.config(text=f"Saved: {os.path.basename(filepath)}")
        messagebox.showinfo("JSON Saved", f"Saved to:\n{filepath}")

    def load_from_json(self):
        if self.is_animating:
            return
        filepath = filedialog.askopenfilename(
            title="Load Secret Santa JSON",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
        )
        if not filepath:
            return
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            messagebox.showerror("Load Error", f"Invalid JSON file:\n{exc}")
            return

        if not isinstance(data, dict) or not isinstance(
            data.get("participants"), list
        ):
            messagebox.showerror(
                "Invalid Format", "JSON must contain a 'participants' list."
            )
            return

        loaded_p = []
        seen = set()
        for item in data["participants"]:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            email = str(item.get("email", "")).strip()
            if name and email and self.is_valid_email(email) and name not in seen:
                loaded_p.append({"name": name, "email": email})
                seen.add(name)

        loaded_e = []
        for rule in data.get("exclusions", []):
            if not isinstance(rule, dict):
                continue
            a = str(rule.get("person_a", "")).strip()
            b = str(rule.get("person_b", "")).strip()
            bidir = bool(rule.get("bidirectional", True))
            if a in seen and b in seen and a != b:
                loaded_e.append((a, b, bidir))

        self.participants = loaded_p
        self.exclusions = loaded_e
        self.rebuild_participant_listbox()
        self.rebuild_exclusion_listbox()
        self.refresh_dropdowns()
        self.json_status_label.config(text=f"Loaded: {os.path.basename(filepath)}")
        messagebox.showinfo(
            "JSON Loaded",
            f"Loaded {len(self.participants)} participants and {len(self.exclusions)} exclusion rules.",
        )

    def add_participant(self):
        if self.is_animating:
            return
        name = self.name_entry.get().strip()
        email = self.email_entry.get().strip()
        if not name or not email:
            messagebox.showwarning(
                "Missing Info", "Enter both a name and an email address."
            )
            return
        if not self.is_valid_email(email):
            messagebox.showwarning(
                "Invalid Email", f"'{email}' is not a valid email address."
            )
            return
        if any(p["name"] == name for p in self.participants):
            messagebox.showwarning(
                "Duplicate Name",
                f"'{name}' already exists! Add a last initial.",
            )
            return

        self.participants.append({"name": name, "email": email})
        self.listbox.insert(tk.END, f" 🎄 {name}  <{email}>")
        self.name_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.name_entry.focus()
        self.refresh_dropdowns()

    def remove_participant(self):
        if self.is_animating:
            return
        sel = self.listbox.curselection()
        if not sel:
            return
        removed = self.participants.pop(sel[0])
        self.listbox.delete(sel[0])
        r_name = removed["name"]
        self.exclusions = [
            (a, b, bidir)
            for (a, b, bidir) in self.exclusions
            if a != r_name and b != r_name
        ]
        self.rebuild_exclusion_listbox()
        self.refresh_dropdowns()

    def add_exclusion(self):
        if self.is_animating:
            return
        a = self.person_a_var.get().strip()
        b = self.person_b_var.get().strip()
        bidir = self.both_ways_var.get()
        if not a or not b:
            messagebox.showwarning(
                "Select Both", "Pick two participants from the dropdowns."
            )
            return
        if a == b:
            messagebox.showwarning(
                "Same Person", "Participants already cannot draw themselves."
            )
            return
        for ea, eb, ebidir in self.exclusions:
            if (ea == a and eb == b) or (ebidir and bidir and ea == b and eb == a):
                messagebox.showinfo(
                    "Duplicate Rule", "This exclusion rule already exists."
                )
                return
        self.exclusions.append((a, b, bidir))
        self.rebuild_exclusion_listbox()

    def remove_exclusion(self):
        if self.is_animating:
            return
        sel = self.excl_listbox.curselection()
        if not sel:
            return
        self.exclusions.pop(sel[0])
        self.rebuild_exclusion_listbox()

    def build_forbidden_map(self, names):
        forbidden = {name: {name} for name in names}
        for a, b, bidir in self.exclusions:
            if a in forbidden and b in forbidden:
                forbidden[a].add(b)
                if bidir:
                    forbidden[b].add(a)
        return forbidden

    def generate_valid_matches(self, names, forbidden):
        givers = sorted(
            names, key=lambda g: len([r for r in names if r not in forbidden[g]])
        )
        used = set()
        assignment = {}

        def backtrack(idx):
            if idx == len(givers):
                return True
            giver = givers[idx]
            candidates = [
                r for r in names if r not in used and r not in forbidden[giver]
            ]
            random.shuffle(candidates)
            for receiver in candidates:
                assignment[giver] = receiver
                used.add(receiver)
                if backtrack(idx + 1):
                    return True
                used.remove(receiver)
                del assignment[giver]
            return False

        if backtrack(0):
            return {g: assignment[g] for g in names}
        return None

    def validate_smtp(self):
        host = self.smtp_host_entry.get().strip()
        port_str = self.smtp_port_entry.get().strip()
        sender = self.sender_email_entry.get().strip()
        password = self.sender_pass_entry.get()
        if not host or not port_str or not sender or not password:
            messagebox.showwarning(
                "SMTP Required",
                "Fill in SMTP Host, Port, Sender Email, and App Password in the SMTP tab.",
            )
            return None
        try:
            port = int(port_str)
        except ValueError:
            messagebox.showwarning(
                "Invalid Port", "Port must be a number (e.g. 587)."
            )
            return None
        return host, port, sender, password

    def test_smtp_connection(self):
        if self.is_animating:
            return
        cfg = self.validate_smtp()
        if cfg is None:
            return
        host, port, sender, password = cfg
        self.stage_canvas.itemconfig(
            self.stage_banner,
            text="🔌 TESTING SMTP CONNECTION...",
            fill="#ffd54f",
        )
        self.root.update_idletasks()
        try:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(sender, password)
        except Exception as exc:
            self.stage_canvas.itemconfig(
                self.stage_banner, text="❌ SMTP TEST FAILED", fill="#ef5350"
            )
            messagebox.showerror(
                "SMTP Failed", f"Connection/login failed:\n{exc}"
            )
            return

        self.stage_canvas.itemconfig(
            self.stage_banner, text="✅ SMTP CONNECTION VERIFIED", fill="#81c784"
        )
        messagebox.showinfo(
            "SMTP Success", f"Connected & authenticated as {sender}."
        )

    # --- Roulette Draw + Gift Pop Animation ---
    def start_draw(self):
        if self.is_animating:
            return
        if len(self.participants) < 3:
            messagebox.showwarning(
                "Need 3+ People", "Add at least 3 participants first."
            )
            return
        cfg = self.validate_smtp()
        if cfg is None:
            return

        names = self.get_names()
        forbidden = self.build_forbidden_map(names)
        matches = self.generate_valid_matches(names, forbidden)
        if matches is None:
            messagebox.showerror(
                "Impossible Rules",
                "No valid assignment satisfies all exclusion rules.\nRemove a rule or add more people.",
            )
            return

        self.smtp_cfg = cfg
        self.matches = matches
        self.is_animating = True
        self.clear_gift_box()
        self.draw_btn.config(state=tk.DISABLED, text="🎁 SPINNING REELS... 🎁")
        self.anim_step_count = 0
        self.animate_roulette()

    def animate_roulette(self):
        names = self.get_names()
        if self.anim_step_count < self.anim_max_steps:
            a, b = random.sample(names, 2)
            border_gold = (
                "#ffffff" if self.anim_step_count % 2 == 0 else "#ffd54f"
            )
            self.stage_canvas.itemconfig(self.left_card, outline=border_gold)
            self.stage_canvas.itemconfig(self.left_text, text=f"🎁 {a}")
            self.stage_canvas.itemconfig(self.right_text, text=f"🎄 {b}")

            frac = (self.anim_step_count + 1) / self.anim_max_steps
            bar_end = 24 + int(556 * (frac * 0.7))
            self.stage_canvas.coords(self.progress_bar, 24, 108, bar_end, 118)

            self.stage_canvas.itemconfig(
                self.stage_banner,
                text=f"✨ SHUFFLING PAIRS ({self.anim_step_count + 1}/{self.anim_max_steps}) ✨",
                fill="#ffd54f",
            )
            self.anim_step_count += 1
            delay = int(35 + (self.anim_step_count**1.45))
            self.root.after(delay, self.animate_roulette)
        else:
            self.gift_pop_frame = 0
            self.animate_gift_pop()

    def animate_gift_pop(self):
        if self.gift_pop_frame < self.gift_pop_total:
            t = self.gift_pop_frame / max(1, self.gift_pop_total - 1)
            bounce_y = 62 - abs(math.sin(t * math.pi * 2)) * 12 * (1 - t * 0.4)
            lid_lift = 14.0 * math.sin(t * math.pi)
            self.draw_gift_box(302, bounce_y, lid_lift=lid_lift)

            frac = 0.7 + 0.3 * t
            bar_end = 24 + int(556 * frac)
            self.stage_canvas.coords(self.progress_bar, 24, 108, bar_end, 118)

            if self.gift_pop_frame == self.gift_pop_total // 2:
                self.spawn_confetti(origin_x=302, origin_y=52, count=36)

            self.stage_canvas.itemconfig(
                self.stage_banner,
                text="🎁 UNLOCKING SECRET MATCHES... 🎁",
                fill="#ff8a65",
            )
            self.gift_pop_frame += 1
            self.root.after(35, self.animate_gift_pop)
        else:
            self.clear_gift_box()
            self.finalize_matches()

    def save_secret_files(self, folder="Secret_Santa_Results"):
        os.makedirs(folder, exist_ok=True)
        for giver, receiver in self.matches.items():
            safe = "".join(
                c for c in giver if c.isalnum() or c in (" ", "_")
            ).rstrip()
            path = os.path.join(folder, f"{safe}_SECRET.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("🎄✨ OFFICIAL SECRET SANTA ASSIGNMENT ✨🎄\n")
                f.write("=" * 42 + "\n\n")
                f.write(f"Hello {giver}!\n\n")
                f.write(f"You are the Secret Santa for: 🎁 {receiver} 🎁\n\n")
                f.write("Shhh! Keep it a secret! 🤫\n")
        return folder

    def send_emails(self):
        host, port, sender, password = self.smtp_cfg
        email_map = self.get_email_map()
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)
            for giver, receiver in self.matches.items():
                msg = EmailMessage()
                msg["Subject"] = "🎄 Your Official Secret Santa Assignment!"
                msg["From"] = sender
                msg["To"] = email_map[giver]
                msg.set_content(
                    f"Hello {giver},\n\n"
                    f"Your Secret Santa match is: {receiver}\n\n"
                    "Keep it a secret until gift exchange day!\n"
                    "Happy Holidays!"
                )
                server.send_message(msg)

    def finalize_matches(self):
        backup_note = ""
        if self.save_files_var.get():
            folder = self.save_secret_files()
            backup_note = f"\nBackup .txt files saved in '{folder}/'."

        self.stage_canvas.itemconfig(
            self.stage_banner,
            text="📧 SENDING ENCRYPTED SECRET EMAILS...",
            fill="#81c784",
        )
        self.root.update_idletasks()

        try:
            self.send_emails()
        except Exception as exc:
            self.is_animating = False
            self.draw_btn.config(
                state=tk.NORMAL, text="🎄 SPIN, POP & SEND MATCHES 🎄"
            )
            self.stage_canvas.itemconfig(
                self.stage_banner, text="❌ DELIVERY ERROR", fill="#ef5350"
            )
            messagebox.showerror(
                "Delivery Failed", f"Could not send emails:\n{exc}{backup_note}"
            )
            return

        self.spawn_confetti(origin_x=302, origin_y=45, count=48)
        self.stage_canvas.coords(self.progress_bar, 24, 108, 580, 118)
        self.stage_canvas.itemconfig(self.left_text, text="🔒 SECRET")
        self.stage_canvas.itemconfig(self.right_text, text="✅ SENT")
        self.stage_canvas.itemconfig(
            self.stage_banner,
            text="🎉 ALL MATCHES LOCKED & EMAILED! 🎉",
            fill="#81c784",
        )
        self.is_animating = False
        self.draw_btn.config(
            state=tk.NORMAL, text="🎄 SPIN, POP & SEND MATCHES 🎄"
        )
        messagebox.showinfo(
            "Secret Santa Complete",
            f"Sent {len(self.matches)} spoiler-free Secret Santa emails!{backup_note}",
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = AnimatedSecretSantaApp(root)
    root.mainloop()