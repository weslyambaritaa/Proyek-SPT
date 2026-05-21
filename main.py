"""
=============================================================================
  PROYEK SPT - SIMULASI CONCURRENT PROGRAMMING (VERSI GUI INTERAKTIF)
=============================================================================
  Kode asli: Demonstrasi teknis W9-W13 (asyncio, multiprocessing, lock, retry)
  Modifikasi: Penambahan GUI Tkinter untuk visualisasi real-time
               Semua logika asli dipertahankan 100%
=============================================================================
"""

import asyncio
import random
import time
import threading
import multiprocessing
from multiprocessing import Pool
from threading import Lock

# ============================================================
# [TAMBAHAN GUI] Import library Tkinter (bawaan Python)
# ============================================================
import tkinter as tk
from tkinter import ttk, scrolledtext
from datetime import datetime

# Diperlukan agar multiprocessing bekerja dengan benar saat dikemas (freeze)
multiprocessing.freeze_support()


# ============================================================
# [TAMBAHAN GUI] Struktur data untuk komunikasi GUI <-> Logic
# ============================================================
class GUIBridge:
    """
    Jembatan komunikasi antara logika asinkron/multiprocessing
    dengan antarmuka GUI Tkinter. Menggunakan thread-safe queue
    agar tidak ada race condition antara event loop asyncio
    dan Tkinter main loop.
    """
    def __init__(self):
        import queue
        self.queue = queue.Queue()

    def put(self, event_type, **kwargs):
        """Kirim event ke antrian GUI."""
        self.queue.put({"type": event_type, **kwargs})

    def get_all(self):
        """Ambil semua event yang menunggu."""
        events = []
        while not self.queue.empty():
            try:
                events.append(self.queue.get_nowait())
            except Exception:
                break
        return events


# ============================================================
# VARIABEL GLOBAL (dimodifikasi agar bisa diinjeksi oleh GUI)
# ============================================================

# [KODE ASLI] Lock untuk sinkronisasi shared resource
lock = Lock()

# [KODE ASLI] Shared resource
processed_files = []

# [TAMBAHAN GUI] Bridge global untuk komunikasi dengan GUI
gui_bridge = None


# =========================
# W9: FAULT TOLERANCE
# =========================
# [KODE ASLI - tidak diubah, hanya ditambah notifikasi ke gui_bridge]
def safe_processing(file_id):
    """
    [KODE ASLI] Memproses file dengan retry mechanism.
    30% kemungkinan gagal, retry hingga 3 kali.
    CPU-bound: loop 1 juta iterasi.
    """
    retry = 3
    while retry > 0:
        try:
            # [KODE ASLI] Simulasi kemungkinan gagal (probabilitas 30%)
            if random.random() < 0.3:
                raise Exception("Random Processing Error")

            # [KODE ASLI] Simulasi proses CPU yang berat
            total = 0
            for i in range(1000000):
                total += i * i

            return f"File-{file_id} processed successfully"

        except Exception as e:
            # [TAMBAHAN GUI] Notifikasi error ke antrian GUI
            if gui_bridge:
                gui_bridge.put("log",
                    msg=f"[ERROR] File-{file_id}: {e}",
                    level="error")
                retry -= 1
                gui_bridge.put("log",
                    msg=f"[RETRY] File-{file_id} — Sisa retry: {retry}",
                    level="warning")
                gui_bridge.put("status",
                    file_id=file_id,
                    status="retrying",
                    retry_left=retry)
            else:
                print(f"[ERROR] File-{file_id}: {e}")
                retry -= 1
                print(f"[RETRY] Remaining retry: {retry}")

    return f"File-{file_id} FAILED"


# =========================
# W13: MULTIPROCESSING
# =========================
# [KODE ASLI - tidak diubah]
def multiprocessing_task(file_id):
    """
    [KODE ASLI] Wrapper untuk dijalankan di proses terpisah.
    Memanggil safe_processing yang CPU-bound.
    """
    result = safe_processing(file_id)
    return result


# =========================
# W10: ASYNCHRONOUS PROGRAMMING
# =========================
# [KODE ASLI - tidak diubah, ditambah notifikasi GUI]
async def async_request(file_id):
    """
    [KODE ASLI] Simulasi I/O-bound request (network delay).
    Non-blocking: menggunakan asyncio.sleep agar coroutine lain
    bisa berjalan selama menunggu.
    """
    # [TAMBAHAN GUI] Notifikasi ke antrian GUI
    if gui_bridge:
        gui_bridge.put("status", file_id=file_id, status="receiving")
        gui_bridge.put("log",
            msg=f"[ASYNC] Menerima File-{file_id}...",
            level="info")
    else:
        print(f"[ASYNC] Receiving File-{file_id}")

    # [KODE ASLI] Simulasi network delay tanpa memblokir server
    await asyncio.sleep(random.uniform(0.5, 2))
    return file_id


# =========================
# W12: CONCURRENCY + SYNC
# =========================
# [KODE ASLI - tidak diubah, ditambah notifikasi GUI]
async def handle_file(file_id):
    """
    [KODE ASLI] Menangani satu file:
    1. Async I/O untuk menerima data
    2. Multiprocessing untuk komputasi CPU-bound
    3. Lock untuk menulis hasil ke shared resource
    """
    # [KODE ASLI] Mengambil data file secara asinkron
    file_data = await async_request(file_id)

    # [TAMBAHAN GUI] Update status ke 'processing'
    if gui_bridge:
        gui_bridge.put("status", file_id=file_id, status="processing")
        gui_bridge.put("log",
            msg=f"[CPU] File-{file_id} masuk antrian multiprocessing...",
            level="info")

    # [KODE ASLI] Menjalankan tugas komputasi menggunakan CPU multiprocessing
    loop = asyncio.get_event_loop()
    with Pool(processes=1) as pool:
        result = await loop.run_in_executor(
            None,
            pool.apply,
            multiprocessing_task,
            (file_data,)
        )

    # [KODE ASLI] Sinkronisasi penulisan hasil akhir (threading.Lock)
    with lock:
        processed_files.append(result)

    # [KODE ASLI] Print result
    print(f"[DONE] {result}")

    # [TAMBAHAN GUI] Update status akhir (sukses/gagal) dan progress
    is_failed = "FAILED" in result
    if gui_bridge:
        gui_bridge.put("status",
            file_id=file_id,
            status="failed" if is_failed else "done")
        gui_bridge.put("log",
            msg=f"[DONE] {result}",
            level="error" if is_failed else "success")
        gui_bridge.put("progress")


# =========================
# MAIN EVENT LOOP
# =========================
# [KODE ASLI - tidak diubah]
async def main():
    """
    [KODE ASLI] Entry point program:
    Membuat 10 task konkuren dan menjalankannya dengan asyncio.gather.
    """
    global processed_files
    processed_files = []  # Reset untuk simulasi ulang

    start = time.time()
    tasks = []

    # [KODE ASLI] Simulasi kedatangan 10 request secara bersamaan
    for i in range(10):
        tasks.append(handle_file(i))

    # [KODE ASLI] Eksekusi secara konkuren
    await asyncio.gather(*tasks)

    end = time.time()

    # [KODE ASLI] Print hasil akhir
    print("\n=== FINAL RESULT ===")
    for item in processed_files:
        print(item)
    print(f"\nExecution Time: {end - start:.2f} seconds")

    # [TAMBAHAN GUI] Kirim notifikasi selesai ke GUI
    if gui_bridge:
        gui_bridge.put("finished",
            elapsed=end - start,
            results=list(processed_files))

    return end - start


# ============================================================
# [TAMBAHAN GUI] KELAS UTAMA ANTARMUKA TKINTER
# ============================================================
class SPTSimulatorApp:
    """
    Antarmuka GUI untuk memvisualisasikan simulasi concurrent programming.
    Menjalankan logika asli (asyncio + multiprocessing) di thread terpisah
    agar Tkinter main loop tidak freeze.
    """

    # Palet warna tema gelap (terminal-style)
    COLORS = {
        "bg":        "#0d1117",
        "panel":     "#161b22",
        "border":    "#30363d",
        "text":      "#e6edf3",
        "dim":       "#8b949e",
        "accent":    "#58a6ff",
        "success":   "#3fb950",
        "error":     "#f85149",
        "warning":   "#d29922",
        "info":      "#79c0ff",
        "waiting":   "#484f58",
        "retrying":  "#d29922",
        "processing":"#58a6ff",
        "receiving": "#bc8cff",
        "done":      "#3fb950",
        "failed":    "#f85149",
        "progress_bg":"#21262d",
        "progress_fg":"#1f6feb",
    }

    STATUS_LABEL = {
        "waiting":    "⏳ Menunggu",
        "receiving":  "📡 Menerima",
        "processing": "⚙️  Memproses",
        "retrying":   "🔄 Retry",
        "done":       "✅ Selesai",
        "failed":     "❌ Gagal",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Proyek SPT — Simulasi Concurrent Programming")
        self.root.configure(bg=self.COLORS["bg"])
        self.root.resizable(True, True)
        self.root.minsize(860, 620)

        # State internal
        self.is_running = False
        self.start_time = None
        self.timer_job = None
        self.file_rows = {}       # {file_id: {"frame", "status_lbl", "retry_lbl"}}
        self.progress_count = 0
        self.total_files = 10

        self._build_ui()
        self._poll_events()       # Mulai polling event dari queue

    # ----------------------------------------------------------
    # BANGUN UI
    # ----------------------------------------------------------
    def _build_ui(self):
        C = self.COLORS

        # ── Header ──────────────────────────────────────────
        header = tk.Frame(self.root, bg=C["panel"], pady=12)
        header.pack(fill="x", padx=0)

        tk.Label(
            header,
            text="  🖥  SIMULASI CONCURRENT PROGRAMMING",
            font=("Courier New", 13, "bold"),
            bg=C["panel"], fg=C["accent"]
        ).pack(side="left", padx=16)

        tk.Label(
            header,
            text="asyncio • multiprocessing • threading.Lock • fault tolerance",
            font=("Courier New", 9),
            bg=C["panel"], fg=C["dim"]
        ).pack(side="left")

        # Tombol di header (kanan)
        btn_frame = tk.Frame(header, bg=C["panel"])
        btn_frame.pack(side="right", padx=16)

        self.btn_start = tk.Button(
            btn_frame,
            text="▶  Mulai Simulasi",
            font=("Courier New", 10, "bold"),
            bg="#238636", fg="white",
            activebackground="#2ea043", activeforeground="white",
            relief="flat", padx=14, pady=6, cursor="hand2",
            command=self._start_simulation
        )
        self.btn_start.pack(side="left", padx=4)

        self.btn_reset = tk.Button(
            btn_frame,
            text="↺  Reset",
            font=("Courier New", 10),
            bg=C["border"], fg=C["text"],
            activebackground="#444c56", activeforeground="white",
            relief="flat", padx=14, pady=6, cursor="hand2",
            command=self._reset
        )
        self.btn_reset.pack(side="left", padx=4)

        # ── Body: dua kolom ──────────────────────────────────
        body = tk.Frame(self.root, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=12, pady=8)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Kolom kiri: daftar file
        left = tk.Frame(body, bg=C["bg"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self._build_file_panel(left)

        # Kolom kanan: log
        right = tk.Frame(body, bg=C["bg"])
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self._build_log_panel(right)

        # ── Footer: progress + timer ─────────────────────────
        self._build_footer()

    def _section_header(self, parent, title):
        C = self.COLORS
        f = tk.Frame(parent, bg=C["panel"], padx=10, pady=7)
        f.pack(fill="x")
        tk.Label(
            f, text=title,
            font=("Courier New", 9, "bold"),
            bg=C["panel"], fg=C["dim"]
        ).pack(side="left")
        return f

    def _build_file_panel(self, parent):
        C = self.COLORS
        self._section_header(parent, "DAFTAR FILE  (10 request)")

        container = tk.Frame(parent, bg=C["panel"], bd=1, relief="flat")
        container.pack(fill="both", expand=True, pady=(1, 0))

        canvas = tk.Canvas(container, bg=C["panel"], highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient="vertical",
                                 command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        self.file_list_frame = tk.Frame(canvas, bg=C["panel"])
        canvas_window = canvas.create_window(
            (0, 0), window=self.file_list_frame, anchor="nw")

        def on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def on_canvas_resize(e):
            canvas.itemconfig(canvas_window, width=e.width)

        self.file_list_frame.bind("<Configure>", on_frame_configure)
        canvas.bind("<Configure>", on_canvas_resize)

        self._populate_file_rows()

    def _populate_file_rows(self):
        C = self.COLORS
        self.file_rows = {}

        for i in range(self.total_files):
            row = tk.Frame(
                self.file_list_frame,
                bg=C["panel"], pady=7, padx=10
            )
            row.pack(fill="x")

            # Separator
            sep = tk.Frame(self.file_list_frame, bg=C["border"], height=1)
            sep.pack(fill="x")

            # Ikon + nama file
            name_frame = tk.Frame(row, bg=C["panel"])
            name_frame.pack(side="left")

            icon_lbl = tk.Label(
                name_frame, text="📄",
                font=("Courier New", 12),
                bg=C["panel"], fg=C["dim"]
            )
            icon_lbl.pack(side="left")

            tk.Label(
                name_frame,
                text=f"  File-{i}",
                font=("Courier New", 10, "bold"),
                bg=C["panel"], fg=C["text"]
            ).pack(side="left")

            # Status badge (kanan)
            right_frame = tk.Frame(row, bg=C["panel"])
            right_frame.pack(side="right")

            retry_lbl = tk.Label(
                right_frame, text="",
                font=("Courier New", 8),
                bg=C["panel"], fg=C["warning"]
            )
            retry_lbl.pack(side="left", padx=(0, 8))

            status_lbl = tk.Label(
                right_frame,
                text=self.STATUS_LABEL["waiting"],
                font=("Courier New", 9),
                bg=C["waiting"], fg=C["text"],
                padx=8, pady=2, relief="flat"
            )
            status_lbl.pack(side="left")

            self.file_rows[i] = {
                "icon": icon_lbl,
                "status_lbl": status_lbl,
                "retry_lbl": retry_lbl
            }

    def _build_log_panel(self, parent):
        C = self.COLORS
        self._section_header(parent, "LOG KEJADIAN")

        self.log_text = scrolledtext.ScrolledText(
            parent,
            font=("Courier New", 9),
            bg="#010409", fg=C["text"],
            insertbackground=C["text"],
            relief="flat", padx=10, pady=8,
            state="disabled",
            wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, pady=(1, 0))

        # Tag warna untuk setiap level log
        self.log_text.tag_config("info",    foreground=C["info"])
        self.log_text.tag_config("success", foreground=C["success"])
        self.log_text.tag_config("error",   foreground=C["error"])
        self.log_text.tag_config("warning", foreground=C["warning"])
        self.log_text.tag_config("system",  foreground=C["dim"])
        self.log_text.tag_config("result",  foreground=C["accent"])
        self.log_text.tag_config("ts",      foreground="#484f58")

    def _build_footer(self):
        C = self.COLORS
        footer = tk.Frame(self.root, bg=C["panel"], pady=10)
        footer.pack(fill="x", padx=0, side="bottom")

        inner = tk.Frame(footer, bg=C["panel"])
        inner.pack(fill="x", padx=16)

        # Kiri: progress bar + teks
        left = tk.Frame(inner, bg=C["panel"])
        left.pack(side="left", fill="x", expand=True)

        progress_top = tk.Frame(left, bg=C["panel"])
        progress_top.pack(fill="x")

        tk.Label(
            progress_top,
            text="PROGRESS",
            font=("Courier New", 8, "bold"),
            bg=C["panel"], fg=C["dim"]
        ).pack(side="left")

        self.progress_label = tk.Label(
            progress_top,
            text="0 / 10",
            font=("Courier New", 8),
            bg=C["panel"], fg=C["text"]
        )
        self.progress_label.pack(side="right")

        # Custom progress bar menggunakan Canvas
        self.progress_canvas = tk.Canvas(
            left, height=10,
            bg=C["progress_bg"],
            highlightthickness=0, relief="flat"
        )
        self.progress_canvas.pack(fill="x", pady=(4, 0))
        self.progress_bar_rect = None
        self.progress_canvas.bind("<Configure>", self._draw_progress_bar)

        # Kanan: timer
        right = tk.Frame(inner, bg=C["panel"])
        right.pack(side="right")

        tk.Label(
            right,
            text="WAKTU",
            font=("Courier New", 8, "bold"),
            bg=C["panel"], fg=C["dim"]
        ).pack()

        self.timer_label = tk.Label(
            right,
            text="0.00 s",
            font=("Courier New", 18, "bold"),
            bg=C["panel"], fg=C["accent"]
        )
        self.timer_label.pack()

    # ----------------------------------------------------------
    # LOGIKA PROGRESS BAR
    # ----------------------------------------------------------
    def _draw_progress_bar(self, event=None):
        canvas = self.progress_canvas
        canvas.delete("all")
        width = canvas.winfo_width()
        height = 10
        if width <= 1:
            return
        fill_w = int(width * self.progress_count / self.total_files)
        if fill_w > 0:
            canvas.create_rectangle(
                0, 0, fill_w, height,
                fill=self.COLORS["progress_fg"],
                outline=""
            )

    # ----------------------------------------------------------
    # UPDATE STATUS FILE
    # ----------------------------------------------------------
    def _update_file_status(self, file_id, status, retry_left=None):
        C = self.COLORS
        if file_id not in self.file_rows:
            return
        row = self.file_rows[file_id]
        label_text = self.STATUS_LABEL.get(status, status)
        color = C.get(status, C["dim"])

        row["status_lbl"].config(
            text=label_text,
            bg=color,
            fg="white" if status != "waiting" else C["text"]
        )

        if status == "done":
            row["icon"].config(fg=C["success"])
        elif status == "failed":
            row["icon"].config(fg=C["error"])
        elif status == "processing":
            row["icon"].config(fg=C["accent"])
        elif status == "receiving":
            row["icon"].config(fg=C["COLORS"] if "COLORS" in C else "#bc8cff")

        if retry_left is not None:
            row["retry_lbl"].config(text=f"retry:{retry_left}")
        elif status in ("done", "failed"):
            row["retry_lbl"].config(text="")

    # ----------------------------------------------------------
    # LOG
    # ----------------------------------------------------------
    def _append_log(self, msg, level="info"):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{ts}] ", "ts")
        self.log_text.insert("end", msg + "\n", level)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    # ----------------------------------------------------------
    # POLLING EVENT DARI ASYNCIO/MULTIPROCESSING
    # ----------------------------------------------------------
    def _poll_events(self):
        """
        [TAMBAHAN GUI] Dipanggil setiap 50ms oleh Tkinter.
        Mengambil semua event dari queue dan memperbarui GUI.
        """
        if gui_bridge:
            for event in gui_bridge.get_all():
                t = event["type"]

                if t == "status":
                    self._update_file_status(
                        event["file_id"],
                        event["status"],
                        event.get("retry_left")
                    )

                elif t == "log":
                    self._append_log(event["msg"], event.get("level", "info"))

                elif t == "progress":
                    self.progress_count += 1
                    self.progress_label.config(
                        text=f"{self.progress_count} / {self.total_files}")
                    self._draw_progress_bar()

                elif t == "finished":
                    self._on_finished(event["elapsed"], event["results"])

        self.root.after(50, self._poll_events)

    # ----------------------------------------------------------
    # KONTROL SIMULASI
    # ----------------------------------------------------------
    def _start_simulation(self):
        if self.is_running:
            return

        self.is_running = True
        self.btn_start.config(state="disabled", bg="#238636")
        self.btn_reset.config(state="disabled")

        self._append_log("=" * 50, "system")
        self._append_log("  SIMULASI DIMULAI", "result")
        self._append_log(
            "  10 request dikirim secara konkuren via asyncio.gather", "system")
        self._append_log("=" * 50, "system")

        self.start_time = time.time()
        self._update_timer()

        # Jalankan event loop asyncio di thread terpisah
        # agar Tkinter main loop tidak freeze
        thread = threading.Thread(target=self._run_asyncio, daemon=True)
        thread.start()

    def _run_asyncio(self):
        """
        [TAMBAHAN GUI] Menjalankan main() dari kode asli
        di thread terpisah dengan event loop baru.
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(main())
        finally:
            loop.close()

    def _update_timer(self):
        """[TAMBAHAN GUI] Perbarui tampilan timer setiap 100ms."""
        if self.start_time and self.is_running:
            elapsed = time.time() - self.start_time
            self.timer_label.config(text=f"{elapsed:.2f} s")
            self.timer_job = self.root.after(100, self._update_timer)

    def _on_finished(self, elapsed, results):
        """[TAMBAHAN GUI] Dipanggil saat seluruh simulasi selesai."""
        self.is_running = False
        if self.timer_job:
            self.root.after_cancel(self.timer_job)

        self.timer_label.config(text=f"{elapsed:.2f} s", fg=self.COLORS["success"])

        self._append_log("=" * 50, "system")
        self._append_log("  HASIL AKHIR", "result")
        for r in results:
            lv = "error" if "FAILED" in r else "success"
            self._append_log(f"  {r}", lv)

        success = sum(1 for r in results if "FAILED" not in r)
        fail    = len(results) - success
        self._append_log("─" * 50, "system")
        self._append_log(
            f"  ✅ Sukses: {success}   ❌ Gagal: {fail}   "
            f"⏱ Waktu: {elapsed:.2f}s",
            "result"
        )
        self._append_log("=" * 50, "system")

        self.btn_reset.config(state="normal")

    def _reset(self):
        """[TAMBAHAN GUI] Reset seluruh tampilan ke kondisi awal."""
        global processed_files, gui_bridge
        processed_files = []
        gui_bridge = GUIBridge()

        self.is_running = False
        self.start_time = None
        self.progress_count = 0

        if self.timer_job:
            self.root.after_cancel(self.timer_job)

        self.timer_label.config(text="0.00 s", fg=self.COLORS["accent"])
        self.progress_label.config(text="0 / 10")
        self._draw_progress_bar()

        # Bersihkan log
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

        # Reset baris file
        for widget in self.file_list_frame.winfo_children():
            widget.destroy()
        self._populate_file_rows()

        # Aktifkan tombol mulai
        self.btn_start.config(state="normal", bg="#238636")


# ============================================================
# [TAMBAHAN GUI] ENTRY POINT
# ============================================================
def run_gui():
    """Inisialisasi GUI dan mulai Tkinter main loop."""
    global gui_bridge
    gui_bridge = GUIBridge()

    root = tk.Tk()

    # Ikon & styling window
    root.geometry("960x680")
    try:
        # Coba set ikon (opsional, boleh gagal)
        root.iconbitmap(default="")
    except Exception:
        pass

    app = SPTSimulatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    # Wajib untuk kompatibilitas multiprocessing di Windows
    multiprocessing.freeze_support()
    run_gui()