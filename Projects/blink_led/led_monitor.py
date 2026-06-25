import tkinter as tk
from tkinter import ttk
import serial
import serial.tools.list_ports
import threading
import time

NUM_LEDS = 3
LED_LABELS = ["LED 1\nPin 5", "LED 2\nPin 16", "LED 3\nPin 17"]
BAUD_RATE = 115200

COLOR_OFF = "#2d2d2d"
COLOR_BG = "#1a1a2e"
COLOR_PANEL = "#16213e"
COLOR_ACCENT = "#0f3460"

LED_COLORS = [
    ("#FF3B3B", "#FF0000", "#3d0000"),  # LED 1 - Đỏ
    ("#FFD700", "#FFA500", "#3d2e00"),  # LED 2 - Vàng
    ("#00FF22", "#028518", "#002506"),  # LED 3 - Xanh
]

SPEED_MIN = 50
SPEED_MAX = 2000
SPEED_DEFAULT = 1000

MODES = [
    (1, "Lên / Xuống"),
    (2, "Nhấp nháy"),
    (3, "Rượt đuổi"),
]


class LedMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("LED Monitor")
        self.root.configure(bg=COLOR_BG)
        self.root.resizable(False, False)

        self.serial_conn = None
        self.running = False
        self.current_mode = tk.IntVar(value=1)

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        tk.Label(
            self.root, text="LED RUNNING MONITOR",
            font=("Consolas", 16, "bold"),
            fg="#e0e0e0", bg=COLOR_BG
        ).pack(pady=(20, 10))

        # --- LED display ---
        led_frame = tk.Frame(self.root, bg=COLOR_PANEL, pady=30, padx=40)
        led_frame.pack(padx=30, pady=10, fill="x")

        self.canvases = []
        self.led_label_widgets = []

        for i in range(NUM_LEDS):
            col_frame = tk.Frame(led_frame, bg=COLOR_PANEL)
            col_frame.pack(side="left", expand=True, padx=20)

            canvas = tk.Canvas(col_frame, width=90, height=90,
                               bg=COLOR_PANEL, highlightthickness=0)
            canvas.pack()
            canvas.create_oval(5, 5, 85, 85, fill=COLOR_OFF,
                               outline="#444", width=2, tags=f"glow_{i}")
            canvas.create_oval(15, 15, 75, 75, fill=COLOR_OFF,
                               outline="#555", width=1, tags=f"led_{i}")

            label = tk.Label(col_frame, text=LED_LABELS[i],
                             font=("Consolas", 10),
                             fg="#888888", bg=COLOR_PANEL, justify="center")
            label.pack(pady=(8, 0))

            self.canvases.append(canvas)
            self.led_label_widgets.append(label)

        # --- Status bar ---
        status_frame = tk.Frame(self.root, bg=COLOR_ACCENT, pady=6)
        status_frame.pack(fill="x", padx=30)

        tk.Label(status_frame, text="Trạng thái:", font=("Consolas", 9),
                 fg="#aaa", bg=COLOR_ACCENT).pack(side="left", padx=10)

        self.status_var = tk.StringVar(value="Chưa kết nối")
        self.status_label = tk.Label(
            status_frame, textvariable=self.status_var,
            font=("Consolas", 9, "bold"), fg="#ff6b6b", bg=COLOR_ACCENT
        )
        self.status_label.pack(side="left")

        self.active_led_var = tk.StringVar(value="")
        self.active_led_label = tk.Label(
            status_frame, textvariable=self.active_led_var,
            font=("Consolas", 9, "bold"), fg="#ffffff", bg=COLOR_ACCENT
        )
        self.active_led_label.pack(side="right", padx=10)

        # --- Connection panel ---
        conn_frame = tk.Frame(self.root, bg=COLOR_BG, pady=12)
        conn_frame.pack(padx=30, fill="x")

        tk.Label(conn_frame, text="COM Port:", font=("Consolas", 10),
                 fg="#ccc", bg=COLOR_BG).pack(side="left")

        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(
            conn_frame, textvariable=self.port_var,
            width=14, state="readonly", font=("Consolas", 10)
        )
        self.port_combo.pack(side="left", padx=(6, 10))

        tk.Button(
            conn_frame, text="⟳", font=("Consolas", 12),
            fg="#ccc", bg=COLOR_ACCENT, activebackground="#1a4a80",
            bd=0, cursor="hand2", command=self._refresh_ports, padx=6
        ).pack(side="left", padx=(0, 10))

        self.connect_btn = tk.Button(
            conn_frame, text="Kết nối", font=("Consolas", 10, "bold"),
            fg="white", bg="#27ae60", activebackground="#1e8449",
            bd=0, cursor="hand2", command=self._toggle_connection,
            padx=14, pady=4
        )
        self.connect_btn.pack(side="left")

        # --- Mode selection ---
        mode_outer = tk.Frame(self.root, bg=COLOR_BG, pady=4)
        mode_outer.pack(padx=30, fill="x")

        tk.Label(mode_outer, text="Chế độ:", font=("Consolas", 10),
                 fg="#ccc", bg=COLOR_BG).pack(side="left", padx=(0, 10))

        self.mode_buttons = {}
        mode_btn_frame = tk.Frame(mode_outer, bg=COLOR_BG)
        mode_btn_frame.pack(side="left")

        for mode_id, mode_label in MODES:
            btn = tk.Button(
                mode_btn_frame, text=mode_label,
                font=("Consolas", 10),
                fg="#aaa", bg=COLOR_ACCENT,
                activeforeground="white", activebackground="#1a5fa0",
                bd=0, cursor="hand2", padx=14, pady=5,
                command=lambda m=mode_id: self._set_mode(m)
            )
            btn.pack(side="left", padx=4)
            self.mode_buttons[mode_id] = btn

        self._update_mode_buttons(1)

        # --- Speed control ---
        speed_frame = tk.Frame(self.root, bg=COLOR_PANEL, pady=14, padx=30)
        speed_frame.pack(padx=30, fill="x")

        tk.Label(speed_frame, text="Tốc độ:", font=("Consolas", 10),
                 fg="#ccc", bg=COLOR_PANEL).pack(side="left")

        self.speed_var = tk.IntVar(value=SPEED_DEFAULT)

        tk.Label(speed_frame, text=f"{SPEED_MIN}ms", font=("Consolas", 9),
                 fg="#666", bg=COLOR_PANEL).pack(side="left", padx=(10, 4))

        self.speed_slider = tk.Scale(
            speed_frame, from_=SPEED_MIN, to=SPEED_MAX,
            orient="horizontal", variable=self.speed_var,
            bg=COLOR_PANEL, fg="#ccc", troughcolor=COLOR_ACCENT,
            highlightthickness=0, sliderlength=18, length=180,
            showvalue=False, command=self._on_speed_change
        )
        self.speed_slider.pack(side="left")

        tk.Label(speed_frame, text=f"{SPEED_MAX}ms", font=("Consolas", 9),
                 fg="#666", bg=COLOR_PANEL).pack(side="left", padx=(4, 12))

        self.speed_display = tk.Label(
            speed_frame, text=f"{SPEED_DEFAULT} ms",
            font=("Consolas", 11, "bold"), fg="#FFD700", bg=COLOR_PANEL,
            width=8
        )
        self.speed_display.pack(side="left")

        # --- Log box ---
        log_frame = tk.Frame(self.root, bg=COLOR_BG)
        log_frame.pack(padx=30, pady=(8, 20), fill="both")

        tk.Label(log_frame, text="Log UART:", font=("Consolas", 9),
                 fg="#666", bg=COLOR_BG).pack(anchor="w")

        self.log_text = tk.Text(
            log_frame, height=6, width=50,
            bg="#0d0d0d", fg="#00ff88",
            font=("Consolas", 9), bd=0, insertbackground="white",
            state="disabled"
        )
        self.log_text.pack(fill="x")

        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def _update_mode_buttons(self, active_mode):
        for mode_id, btn in self.mode_buttons.items():
            if mode_id == active_mode:
                btn.config(fg="white", bg="#1a6fb5")
            else:
                btn.config(fg="#aaa", bg=COLOR_ACCENT)

    def _set_mode(self, mode_id):
        self.current_mode.set(mode_id)
        self._update_mode_buttons(mode_id)
        self._set_led(-1)
        self.active_led_var.set("")
        if self.running and self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write(f"M:{mode_id}\n".encode())
                self._log(f"Đổi chế độ → {MODES[mode_id - 1][1]}")
            except Exception:
                pass

    def _on_speed_change(self, val):
        ms = int(float(val))
        self.speed_display.config(text=f"{ms} ms")
        if self.running and self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.write(f"S:{ms}\n".encode())
            except Exception:
                pass

    def _refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.port_combo["values"] = ports
        if ports:
            self.port_combo.set(ports[0])

    def _toggle_connection(self):
        if self.running:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        port = self.port_var.get()
        if not port:
            self._log("Vui lòng chọn COM port!")
            return
        try:
            self.serial_conn = serial.Serial(port, BAUD_RATE, timeout=1)
            self.running = True
            self.connect_btn.config(text="Ngắt kết nối", bg="#e74c3c",
                                    activebackground="#c0392b")
            self.status_var.set(f"Đã kết nối: {port} @ {BAUD_RATE}")
            self.status_label.config(fg="#2ecc71")
            self._log(f"Kết nối thành công: {port}")
            # Gửi tốc độ và chế độ hiện tại
            ms = self.speed_var.get()
            mode_id = self.current_mode.get()
            self.serial_conn.write(f"S:{ms}\n".encode())
            self.serial_conn.write(f"M:{mode_id}\n".encode())
            thread = threading.Thread(target=self._read_serial, daemon=True)
            thread.start()
        except serial.SerialException as e:
            self._log(f"Lỗi: {e}")

    def _disconnect(self):
        self.running = False
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.serial_conn = None
        self.connect_btn.config(text="Kết nối", bg="#27ae60",
                                activebackground="#1e8449")
        self.status_var.set("Đã ngắt kết nối")
        self.status_label.config(fg="#ff6b6b")
        self.active_led_var.set("")
        self._set_led(-1)
        self._log("Đã ngắt kết nối.")

    def _read_serial(self):
        while self.running:
            try:
                line = self.serial_conn.readline().decode("utf-8").strip()
                if not line:
                    continue
                if line.startswith("A:"):
                    state = line[2:] == "1"
                    self.root.after(0, self._update_blink, state)
                elif line.isdigit():
                    idx = int(line)
                    if 0 <= idx < NUM_LEDS:
                        self.root.after(0, self._update_led, idx)
            except Exception:
                if self.running:
                    self.root.after(0, self._disconnect)
                break

    def _update_led(self, idx):
        self._set_led(idx)
        color_on = LED_COLORS[idx][0]
        label_text = LED_LABELS[idx].replace("\n", " ")
        self.active_led_var.set(f"Đang sáng: {label_text}")
        self.active_led_label.config(fg=color_on)

    def _update_blink(self, all_on):
        if all_on:
            for i, canvas in enumerate(self.canvases):
                color_on, color_glow, color_glow_bg = LED_COLORS[i]
                canvas.itemconfig(f"led_{i}", fill=color_on, outline=color_glow)
                canvas.itemconfig(f"glow_{i}", fill=color_glow_bg, outline=color_glow)
                self.led_label_widgets[i].config(fg=color_on)
            self.active_led_var.set("Tất cả sáng")
            self.active_led_label.config(fg="#ffffff")
        else:
            self._set_led(-1)
            self.active_led_var.set("Tất cả tắt")
            self.active_led_label.config(fg="#555")

    def _set_led(self, active_idx):
        for i, canvas in enumerate(self.canvases):
            color_on, color_glow, color_glow_bg = LED_COLORS[i]
            if i == active_idx:
                canvas.itemconfig(f"led_{i}", fill=color_on, outline=color_glow)
                canvas.itemconfig(f"glow_{i}", fill=color_glow_bg, outline=color_glow)
                self.led_label_widgets[i].config(fg=color_on)
            else:
                canvas.itemconfig(f"led_{i}", fill=COLOR_OFF, outline="#555")
                canvas.itemconfig(f"glow_{i}", fill=COLOR_OFF, outline="#444")
                self.led_label_widgets[i].config(fg="#888888")

    def _log(self, msg):
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {msg}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def on_close(self):
        self._disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = LedMonitorApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
