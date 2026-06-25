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

# Màu riêng cho từng LED: (màu sáng, màu glow viền, màu nền glow)
LED_COLORS = [
    ("#FF3B3B", "#FF0000", "#3d0000"),  # LED 1 - Đỏ
    ("#FFD700", "#FFA500", "#3d2e00"),  # LED 2 - Vàng
    ("#00FF22", "#028518", "#002506"),  # LED 3 - Xanh
]


class LedMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("LED Monitor")
        self.root.configure(bg=COLOR_BG)
        self.root.resizable(False, False)

        self.serial_conn = None
        self.running = False
        self.current_led = tk.IntVar(value=-1)

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        # Title
        title = tk.Label(
            self.root, text="LED RUNNING MONITOR",
            font=("Consolas", 16, "bold"),
            fg="#e0e0e0", bg=COLOR_BG
        )
        title.pack(pady=(20, 10))

        # LED display frame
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

            # Outer glow ring
            canvas.create_oval(5, 5, 85, 85, fill=COLOR_OFF,
                                outline="#444", width=2, tags=f"glow_{i}")
            # Inner circle
            canvas.create_oval(15, 15, 75, 75, fill=COLOR_OFF,
                                outline="#555", width=1, tags=f"led_{i}")

            label = tk.Label(col_frame, text=LED_LABELS[i],
                             font=("Consolas", 10),
                             fg="#888888", bg=COLOR_PANEL,
                             justify="center")
            label.pack(pady=(8, 0))

            self.canvases.append(canvas)
            self.led_label_widgets.append(label)

        # Status bar
        status_frame = tk.Frame(self.root, bg=COLOR_ACCENT, pady=6)
        status_frame.pack(fill="x", padx=30)

        tk.Label(status_frame, text="Trạng thái:", font=("Consolas", 9),
                 fg="#aaa", bg=COLOR_ACCENT).pack(side="left", padx=10)

        self.status_var = tk.StringVar(value="Chưa kết nối")
        self.status_label = tk.Label(
            status_frame, textvariable=self.status_var,
            font=("Consolas", 9, "bold"),
            fg="#ff6b6b", bg=COLOR_ACCENT
        )
        self.status_label.pack(side="left")

        self.active_led_var = tk.StringVar(value="")
        tk.Label(
            status_frame, textvariable=self.active_led_var,
            font=("Consolas", 9), fg="#FFD700", bg=COLOR_ACCENT
        ).pack(side="right", padx=10)

        # Connection panel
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

        self.refresh_btn = tk.Button(
            conn_frame, text="⟳", font=("Consolas", 12),
            fg="#ccc", bg=COLOR_ACCENT, activebackground="#1a4a80",
            bd=0, cursor="hand2", command=self._refresh_ports, padx=6
        )
        self.refresh_btn.pack(side="left", padx=(0, 10))

        self.connect_btn = tk.Button(
            conn_frame, text="Kết nối", font=("Consolas", 10, "bold"),
            fg="white", bg="#27ae60", activebackground="#1e8449",
            bd=0, cursor="hand2", command=self._toggle_connection,
            padx=14, pady=4
        )
        self.connect_btn.pack(side="left")

        # Log box
        log_frame = tk.Frame(self.root, bg=COLOR_BG)
        log_frame.pack(padx=30, pady=(0, 20), fill="both")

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
                if line.isdigit():
                    idx = int(line)
                    if 0 <= idx < NUM_LEDS:
                        self.root.after(0, self._update_led, idx, line)
            except Exception:
                if self.running:
                    self.root.after(0, self._disconnect)
                break

    def _update_led(self, idx, raw):
        self._set_led(idx)
        self.active_led_var.set(f"Đang sáng: {LED_LABELS[idx].replace(chr(10), ' ')}")
        self._log(f"UART → {raw}  ({LED_LABELS[idx].replace(chr(10), ' ')})")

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
