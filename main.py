import tkinter as tk
from tkinter import ttk, messagebox
import customtkinter as ctk
import webbrowser
import time
from math import ceil
from datetime import datetime
from typing import Any
from models import Service, TERDAFTAR, DIAMBIL, DIBATALKAN, wa_link, normalize_contact, now_str
from storage import Storage
from manager import QueueManager, fmt_eta, fmt_countdown, fmt_wait_eta
from assets.theme import *

# ---------------------------------------------------------------- GUI FORM
class RegistrationForm(ctk.CTkToplevel):
    def __init__(self, parent, services):
        super().__init__(parent)
        self.title("Pendaftaran Kendaraan")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color=BG)
        self.result = None

        frm = ctk.CTkFrame(self, fg_color=CARD, corner_radius=RADIUS_CARD)
        frm.pack(padx=PAD, pady=PAD)
        self.vars: dict[str, Any] = {k: tk.StringVar() for k in ("nama", "hp", "kendaraan", "plat")}
        self.vars["kendaraan"].set(["Motor", "Mobil"][0])

        fields = (
            ("Nama customer", "nama"),
            ("No HP (WA)", "hp"),
            ("Kendaraan", "kendaraan"),
            ("Plat nomor", "plat"),
        )
        for row, (label, key) in enumerate(fields):
            ctk.CTkLabel(frm, text=label, font=cfont("button"), text_color=TEXT).grid(
                row=row, column=0, sticky="w", padx=(PAD, 12), pady=6
            )
            if key == "kendaraan":
                ctk.CTkComboBox(
                    frm, variable=self.vars[key], values=["Motor", "Mobil"],
                    state="readonly", width=250, font=cfont("button"), **COMBO
                ).grid(row=row, column=1, sticky="ew", padx=(0, PAD), pady=6)
            else:
                ctk.CTkEntry(
                    frm, textvariable=self.vars[key], width=250,
                    font=cfont("button"), **ENTRY
                ).grid(row=row, column=1, sticky="ew", padx=(0, PAD), pady=6)

        ctk.CTkLabel(frm, text="Layanan", font=cfont("button"), text_color=TEXT).grid(
            row=4, column=0, sticky="nw", padx=(PAD, 12), pady=6
        )
        service_frame = ctk.CTkFrame(frm, fg_color="transparent")
        service_frame.grid(row=4, column=1, sticky="w", padx=(0, PAD), pady=6)
        self.services = {service.name: service for service in services}
        self.service_vars = {}
        for row, service in enumerate(services):
            var = tk.BooleanVar(value=False)
            self.service_vars[service.name] = var
            ctk.CTkCheckBox(
                service_frame,
                text=f"{service.name} ({service.duration} menit)",
                variable=var,
                command=self.update_total_duration,
                font=cfont("button"), **CHECKBOX
            ).grid(row=row, column=0, sticky="w", pady=2)
        self.total_duration_var = tk.StringVar()
        ctk.CTkLabel(
            frm, textvariable=self.total_duration_var,
            font=cfont("button_sm"), text_color=MUTE
        ).grid(row=5, column=1, sticky="w", padx=(0, PAD), pady=(2, 8))
        self.update_total_duration()

        btns = ctk.CTkFrame(frm, fg_color="transparent")
        btns.grid(row=6, column=0, columnspan=2, sticky="e", padx=PAD, pady=(8, PAD))
        ctk.CTkButton(
            btns, text="Batal", width=100, font=cfont("button"),
            **BTN["outline"], command=self.destroy
        ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            btns, text="Simpan", width=100, font=cfont("button"),
            **BTN["primary"], command=self.submit
        ).pack(side="right")

        self.bind("<Escape>", lambda _: self.destroy())
        self.update_idletasks()        
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")
        self.grab_set()
        set_window_icon(self)

    def update_total_duration(self):
        total = sum(
            self.services[name].duration
            for name, var in self.service_vars.items()
            if var.get()
        )
        self.total_duration_var.set(f"Total durasi: {total} menit")

    def submit(self):
        d = {k: v.get().strip() for k, v in self.vars.items()}
        if not d["nama"] or not d["plat"]:
            messagebox.showwarning("Form", "Nama dan plat wajib diisi.", parent=self)
            return
        d["layanan"] = [
            name for name, var in self.service_vars.items() if var.get()
        ]
        if not d["layanan"]:
            messagebox.showwarning("Form", "Pilih minimal satu layanan.", parent=self)
            return
        hp = normalize_contact(d["hp"])
        if hp is None:
            messagebox.showwarning("Form", "Format no HP salah. Contoh: 0812-3456-7890", parent=self)
            return
        d["nama"] = d["nama"].strip().title()
        d["hp"] = hp
        d["plat"] = d["plat"].upper()
        self.result = d
        self.destroy()

# ---------------------------------------------------------------- GUI RECEIPT
class ReceiptDialog(ctk.CTkToplevel):
    def __init__(self, parent, ticket_text, ticket_path, question=None, on_confirm=None):
        super().__init__(parent)
        self.ticket_path = ticket_path
        self.on_confirm = on_confirm
        self.title("Struk Tiket" if question else "Tiket Pendaftaran")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color=BG)

        content = ctk.CTkFrame(self, fg_color=CARD, corner_radius=RADIUS_CARD)
        content.pack(fill="both", expand=True, padx=PAD, pady=PAD)
        preview = ctk.CTkTextbox(
            content, width=295  , height=330, wrap="none",
            font=cfont("ticket"), activate_scrollbars=True, **TEXTBOX
        )
        preview.insert("1.0", ticket_text)
        preview.configure(state="disabled")
        preview.pack(padx=PAD, pady=(PAD, 0))

        if question:
            ctk.CTkLabel(
                content, text=question, font=cfont("button"),
                text_color=MUTE, wraplength=340
            ).pack(pady=(12, 4), padx=PAD)

        buttons = ctk.CTkFrame(content, fg_color="transparent")
        buttons.pack(fill="x", padx=PAD, pady=(8, PAD))
        if question:
            ctk.CTkButton(
                buttons, text="Ya", width=90, font=cfont("button"),
                **BTN["primary"], command=self.confirm
            ).pack(side="right", padx=(8, 0))
        else:
            ctk.CTkButton(
                buttons, text="Print", width=90, font=cfont("button"),
                **BTN["primary"], command=self.print_ticket
            ).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            buttons, text="Tidak", width=90, font=cfont("button"),
            **BTN["outline"], command=self.destroy
        ).pack(side="right")

        self.bind("<Escape>", lambda _: self.destroy())
        self.grab_set()
        set_window_icon(self)

    def confirm(self):
        if self.on_confirm:
            self.on_confirm()
        self.destroy()

    def print_ticket(self):
        messagebox.showinfo("Cetak Tiket", f"Tiket berhasil dicetak di {self.ticket_path}", parent=self)
        self.destroy()

# ---------------------------------------------------------------- GUI ADMIN
class AdminWindow:
    def __init__(self, root, manager, storage):
        self.root, self.manager, self.storage = root, manager, storage
        width = root.winfo_screenwidth()
        height = root.winfo_screenheight()
        root.geometry(f"{width/2}x{height/2}")
        root.title("Admin")
        root.configure(fg_color=BG)              
        root.after(10, lambda: root.state("zoomed"))
        root.bind("<F11>", lambda e: root.attributes("-fullscreen", not root.attributes("-fullscreen")))           

        root.columnconfigure(0, weight=3)       
        root.columnconfigure(1, weight=1)     
        root.grid_rowconfigure(0, weight=0)      
        root.grid_rowconfigure(1, weight=3)
        root.grid_rowconfigure(2, weight=3)

        setup_ttk(root)
        self.F = {"bay_kode": cfont("bay_kode"), "bay_idle": cfont("bay_idle")}
        self._bay_state = {}
        self.bay_labels, self.bay_info, self.bay_timer, self.btn_panggil, self.btn_selesai = {},{}, {}, {}, {}

        # top bar 
        self.top_bar = ctk.CTkFrame(root, fg_color="transparent")
        self.top_bar.grid(row=0, column=0, columnspan=2, sticky="we", padx=18, pady=(18, 6))
        self.logo_img = load_logo(height=40)
        if self.logo_img:
            ctk.CTkLabel(self.top_bar, image=self.logo_img, text="", fg_color="transparent").pack(side="left", padx=(16, 8))
        ctk.CTkButton(self.top_bar, text="Hapus semua data", width=170, font=cfont("button"), 
                    **BTN["danger"], command=self.clear_data).pack(side="right")
        ctk.CTkButton(self.top_bar, text="Simpan rekap CSV", width=170, font=cfont("button"), 
                    **BTN["outline"], command=self.export_csv).pack(side="right", padx=(0, 10))

        # main panel
        self.mid_panel = ctk.CTkFrame(root, fg_color=CARD, corner_radius=18)
        self.mid_panel.grid(row=1, column=0, sticky="nsew", padx=(18,8), pady=8)

        header = ctk.CTkFrame(self.mid_panel, fg_color="transparent")
        header.pack(side="top", fill="x", padx=16, pady=(16, 0)) 
        ctk.CTkButton(header, text="+ Daftarkan kendaraan", font=cfont("button"),
                    **BTN["primary"], command=self.add).pack(side="left")
        ctk.CTkButton(header, text="Batalkan", width=70, font=cfont("button_sm"),
                    **{**BTN["danger"], **SMALL}, command=self.cancel).pack(side="right")
        ctk.CTkButton(header, text="Update WA",  width=130, font=cfont("button_sm"),
                    **{**BTN["outline"], **SMALL}, command=self.send_wa_update).pack(side="right", padx=8)
        ctk.CTkButton(header, text="Ambil", width=130, font=cfont("button_sm"),
                    **{**BTN["outline"], **SMALL}, command=self.pickup).pack(side="right")

        self.cols = ("kode", "kendaraan-plat", "layanan", "masuk", "status", "eta", "nama", "hp")
        self.tree = ttk.Treeview(self.mid_panel, columns=self.cols, show="headings")
        for col, text, w in (("kode", "KODE", 70), ("kendaraan-plat", "KENDARAAN", 170),
                            ("layanan", "LAYANAN", 220), ("masuk", "MASUK", 80),
                            ("status", "STATUS", 110), ("eta", "ETA", 120),
                            ("nama", "NAMA", 100), ("hp", "HP", 140)):
            self.tree.heading(col, text=text, anchor="w", )
            self.tree.column(col, width=w, anchor="w", stretch=True)
        self.tree.pack(side="top", fill="both", expand=True, padx=24, pady=16)
        style_tree(self.tree)

        self.log_frame = ctk.CTkFrame(root, fg_color=CARD, corner_radius=18)
        self.log_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 18), pady=8)
        self.activity_frame = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        self.activity_frame.pack(fill="x", padx=16, pady=(16, 4))
        ctk.CTkLabel(self.activity_frame, text="Aktivitas", font=cfont("panel"),
                    text_color=TEXT).pack(side="left", anchor="w", padx=8)
        self.now_var = ctk.StringVar(value="")
        ctk.CTkLabel(self.activity_frame, textvariable=self.now_var, font=cfont("time"), 
                     text_color=MUTE).pack(side="right", anchor="e", padx=16)
        self.log_text = ctk.CTkTextbox(self.log_frame, state="disabled", font=cfont("log"),
                                    fg_color=CARD, text_color=TEXT, wrap="word",
                                    border_width=0, activate_scrollbars=False)
        self.log_text.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # bottom panel
        bottom_panel = ctk.CTkFrame(root, fg_color="transparent")
        bottom_panel.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=10, pady=(6, 18))
        bottom_panel.rowconfigure(0, weight=1)

        for i, bay in enumerate(manager.bays):
            bottom_panel.columnconfigure(i, weight=1, uniform="bays")

            bay_frame = ctk.CTkFrame(bottom_panel, fg_color=CARD, corner_radius=18)
            bay_frame.grid(row=0, column=i, sticky="nsew", padx=8)
            bay_frame.columnconfigure((0, 1), weight=1)
            bay_frame.rowconfigure(0, weight=0)
            bay_frame.rowconfigure(1, weight=2)
            bay_frame.rowconfigure(2, weight=1)

            ctk.CTkLabel(bay_frame, text=bay.name, font=cfont("bay_info"),
                        text_color=MUTE).grid(row=0, column=0, sticky="nw", padx=16, pady=(14, 0))

            state_var = ctk.BooleanVar(value=bay.active)
            label_var = ctk.StringVar(value="Aktif" if bay.active else "Nonaktif")
            switch = ctk.CTkSwitch(bay_frame, textvariable=label_var, variable=state_var,
                                font=cfont("button"), **SWITCH,
                                text_color=TEXT if bay.active else MUTE)
            switch.configure(command=lambda b=bay, s=state_var, l=label_var, sw=switch:
                            self.toggle(b, s, l, sw))
            switch.grid(row=0, column=1, sticky="ne", padx=14, pady=(12, 0))

            detail_frame = ctk.CTkFrame(bay_frame, fg_color="transparent")
            detail_frame.grid(row=1, column=0, sticky="wns", padx=16, pady=8)
            code_label = ctk.CTkLabel(detail_frame, text="-", font=cfont("bay_kode"), text_color=TEXT)
            code_label.pack(side="top", anchor="w")
            timer_label = ctk.CTkLabel(detail_frame, text="", font=cfont("bay_info"),text_color=OK, anchor="w")
            timer_label.pack(side="bottom", anchor="w", pady=(0, 8))
            service_label = ctk.CTkLabel(detail_frame, text=" ", font=cfont("bay_info"), text_color=MUTE)
            service_label.pack(side="bottom", anchor="w", pady=(0, 8))
            vec_label = ctk.CTkLabel(detail_frame, text=" ", font=cfont("bay_info"), text_color=TEXT)
            vec_label.pack(side="bottom", anchor="w")

            self.bay_labels[bay.id] = code_label
            self.bay_info[bay.id] = (vec_label, service_label)
            self.bay_timer[bay.id] = timer_label

            self.btn_panggil[bay.id] = ctk.CTkButton(
                bay_frame, text="Panggil", font=cfont("button"), **BTN["primary"],
                command=lambda c=bay: self.call(c))
            self.btn_panggil[bay.id].grid(row=2, column=0, sticky="ew", padx=(14, 4), pady=(0, 14))

            self.btn_selesai[bay.id] = ctk.CTkButton(
                bay_frame, text="Selesai", font=cfont("button"), **BTN["tint"],
                command=lambda c=bay: self.finish(c))
            self.btn_selesai[bay.id].grid(row=2, column=1, sticky="ew", padx=(4, 14), pady=(0, 14))

        self.tick()
        self.clock_tick()
        set_window_icon(root)

    def add(self):
        form = RegistrationForm(self.root, list(self.manager.services.values()))
        self.root.wait_window(form)         
        if form.result is None:             
            return
        c = self.manager.add_customer(form.result)  
        self.storage.log("ADD", c.number, form.result['plat'])
        price = sum(self.manager.services[name].price for name in c.services)
        ticket_path = self.storage.export_ticket(c, price)
        self.after_action()
        ReceiptDialog(self.root, self.storage.ticket_content(c, price), ticket_path)

    def call(self, bay):
        if bay.current is not None:
            messagebox.showwarning("Bay", "Selesaikan pelanggan saat ini dulu.")
            return
        c = self.manager.call_next(bay)
        if c is None:
            messagebox.showinfo("Antrean", "Tidak ada antrean.")
            return
        self.storage.log("CALL", c.number, bay.name)
        self.after_action()

    def finish(self, bay):
        c = self.manager.finish(bay)
        if c:
            self.storage.log("DONE", c.number, bay.name)
            self.after_action()
            price = sum(self.manager.services[name].price for name in c.services)
            ticket_path = self.storage.export_ticket(c, price)
            ReceiptDialog(
                self.root,
                self.storage.ticket_content(c, price),
                ticket_path,
                question=f"Hubungi {c.nama}, kendaraan sudah selesai?",
                on_confirm=lambda: self.send_wa(c.number),
            )

    def cancel(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.manager.cancel(self.tree.item(sel[0])["values"][0])
        if self.manager.cancel:
            self.storage.log("CANCEL", self.tree.item(sel[0])["values"][0])
        if messagebox.askyesno("Hubungi", f"Hubungi {self.tree.item(sel[0])['values'][0]}, layanan dibatalkan?"):
            self.send_wa(self.tree.item(sel[0])["values"][0])
        self.after_action()

    def pickup(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.manager.pickup(self.tree.item(sel[0])["values"][0])
        if self.manager.pickup:
            self.storage.log("PICKUP", self.tree.item(sel[0])["values"][0])
        if messagebox.askyesno("Hubungi", f"Hubungi {self.tree.item(sel[0])['values'][0]}, terima kasih sudah mengambil kendaraan?"):
            self.send_wa(self.tree.item(sel[0])["values"][0])
        self.after_action()

    def send_wa_update(self):
        sel = self.tree.selection()
        if not sel:
            return
        number = self.tree.item(sel[0])["values"][0]
        self.send_wa(number)
        self.after_action()

    def send_wa(self, number):
        for c in self.manager.customers:
            if c.number == number:
                link = wa_link(c)
                if link is None:
                    messagebox.showinfo("WhatsApp", f"Status {c.status} tidak ada template WA.")
                    return
                webbrowser.open(link)
                return
        messagebox.showwarning("WhatsApp", f"Antrean {number} tidak ditemukan.")
    
    def export_csv(self):
        self.storage.export_csv(self.manager)
        messagebox.showinfo("Rekap", f"Rekap berhasil disimpan di folder {self.storage.exports_dir}/")

    def clear_data(self):
        if messagebox.askyesno("Clear Data", "Apakah yakin ingin menghapus semua data?"):
            self.storage.clear()
            self.manager.customers.clear()
            for bay in self.manager.bays:
                bay.current = None
            self.after_action()
    
    # action handlers
    def toggle(self, bay, state, label, sw):
        active = state.get()
        bay.active = active
        label.set("Aktif" if active else "Nonaktif")
        sw.configure(text_color=TEXT if active else MUTE)
        self.after_action()

    def refresh_bay(self, bay):
        cur = bay.current
        if not bay.active:
            state = ("Nonaktif", MUTE, "bay_idle", False, " ", " ")
        elif cur:
            services = ", ".join(cur.services) if isinstance(cur.services, (list, tuple)) else cur.services
            state = (cur.number, TEXT, "bay_kode", True,
                    f"{cur.kendaraan} • {cur.plat}",       # Motor • B 4256 JJK
                    f"{services} • {cur.nama}")        # Ganti Oli • Dit
        else:
            state = ("Kosong", TEXT, "bay_idle", True, "", "")

        if self._bay_state.get(bay.id) == state:
            return 
        self._bay_state[bay.id] = state
        text, color, font_key, enabled, vec, service = state
        self.bay_labels[bay.id].configure(text=text, text_color=color, font=self.F[font_key])
        v, s = self.bay_info[bay.id]
        v.configure(text=vec)
        s.configure(text=service)

        set_btn_enabled(self.btn_panggil[bay.id], "primary", enabled)
        set_btn_enabled(self.btn_selesai[bay.id], "tint", enabled)

    def after_action(self):
        self.storage.save(self.manager)
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        eta_seconds = self.manager.compute_etas(self.manager.customers, self.manager.bays)
        for c in self.manager.customers:
            if c.status == DIBATALKAN or c.status == DIAMBIL:
                continue
            else:
                kendaraan_plat = f"{c.kendaraan} - {c.plat}"
                service_label = c.service_label()
                if len(service_label) > 30:
                    service_label = service_label[:27] + "..."
                seconds = eta_seconds.get(c.number)
                if c.status == TERDAFTAR and seconds is not None and seconds <= 0:
                    eta = fmt_wait_eta(seconds)
                else:
                    minutes = ceil(seconds / 60) if seconds is not None else None
                    eta = f'± {fmt_eta(minutes)}' if minutes is not None else "—"
                self.tree.insert(
                    "", "end",
                    values=(c.number, kendaraan_plat, service_label, c.created_at[11:16],
                            c.status, eta, c.nama, c.hp),
                    tags=(c.status,)
                )

        for bay in self.manager.bays:
            self.refresh_bay(bay)

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", "".join(self.storage.read_log()))
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clock_tick(self):
        current_time = datetime.strptime(now_str(), "%Y-%m-%d %H:%M:%S")
        self.now_var.set(current_time.strftime("%d %b %Y %H:%M:%S"))
        
        for bay in self.manager.bays:
            cur, txt = bay.current, ""
            started = getattr(cur, "called_at", None) if cur else None
            if bay.active and started:
                if not isinstance(started, datetime):
                    started = datetime.strptime(started, "%Y-%m-%d %H:%M:%S")
                secs = max(0, int((current_time - started).total_seconds()))
                h, r = divmod(secs, 3600)
                m, s = divmod(r, 60)
                txt = f"Berjalan {h}:{m:02}:{s:02}" if h else f"Berjalan {m:02}:{s:02}"

            lbl = self.bay_timer[bay.id]
            if lbl.cget("text") != txt: 
                lbl.configure(text=txt)

        self.root.after(1000, self.clock_tick)
        
    def tick(self):
        self.refresh()
        self.root.after(60000, self.tick)

# ---------------------------------------------------------------- GUI PUBLIC
class PublicDisplay(ctk.CTkToplevel):
    def __init__(self, root, manager):
        super().__init__(root)
        self.manager = manager
        self.title("Publik")
        self.configure(fg_color=PUBLIC_BG)
        self.geometry("800x500+50+50")
        self.bind("<F11>", lambda e: self.attributes("-fullscreen",
                                                      not self.attributes("-fullscreen")))
        ctk.CTkLabel(
            self, text="SEDANG DILAYANI", font=cfont("public_title"),
            text_color=PUBLIC_TEXT
        ).pack(pady=(20, 10))

        self.rows = {}
        for bay in manager.bays:
            row = ctk.CTkFrame(
                self, fg_color=PUBLIC_CARD, corner_radius=RADIUS_CARD
            )
            row.pack(fill="x", padx=40, pady=6)
            ctk.CTkLabel(
                row, text=bay.name, font=cfont("public_bay"),
                text_color=PUBLIC_MUTED, width=180, anchor="w"
            ).pack(side="left", padx=PAD, pady=PAD)
            display = ctk.CTkFrame(row, fg_color="transparent")
            display.pack(side="right", padx=PAD, pady=PAD)
            num = ctk.CTkLabel(
                display, text="-", font=cfont("public_number"),
                text_color=PUBLIC_OK, anchor="e"
            )
            num.pack(side="top", anchor="e")
            countdown = ctk.CTkLabel(
                display, text="", font=cfont("public_eta"),
                text_color=PUBLIC_WARN, anchor="e"
            )
            countdown.pack(side="bottom", anchor="e")
            self.rows[bay.id] = (num, countdown)

        self.next_label = ctk.CTkLabel(
            self, text="Berikutnya:", font=cfont("public_queue"),
            text_color=PUBLIC_TEXT
        )
        self.next_label.pack(side="top", pady=(14, 8), padx=40)
        self.next_rows = []
        for _ in range(5):
            label = ctk.CTkLabel(
                self, text="", font=cfont("public_queue"),
                text_color=PUBLIC_TEXT, anchor="w"
            )
            label.pack(anchor="w", padx=40, pady=2)
            eta = ctk.CTkLabel(
                self, text="", font=cfont("public_queue"),
                text_color=PUBLIC_TEXT, anchor="e"
            )
            eta.pack(anchor="e", padx=40, pady=2)
            self.next_rows.append(label)
        
        self.active_display = []
        self.waiting_display = []
        self.data_updated_at = time.monotonic()
        self.refresh_after_id = None
        self.tick_after_id = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()
        self.tick()
        set_window_icon(self)

    def refresh(self):
        self.data_updated_at = time.monotonic()
        now = datetime.now()
        eta_seconds = self.manager.compute_etas(
            self.manager.customers, self.manager.bays, now=now)
        self.active_display = []
        self.bay_closed = {}
        for bay in self.manager.bays:
            self.bay_closed[bay.id] = not bay.active
            if not bay.active:
                text = "TUTUP"
            else:
                text = bay.current.number if bay.current else "-"
            seconds = eta_seconds.get(bay.current.number) if bay.active and bay.current else None
            self.active_display.append((bay.id, text, seconds))
        
        waiting = [c for c in self.manager.waiting()[:5]]
        waiting.sort(key=lambda c: c.created_at)
        self.waiting_display = [
            (customer, eta_seconds.get(customer.number)) for customer in waiting
        ]
        self.update_text()
        self.refresh_after_id = self.after(2000, self.refresh)

    def update_text(self):
        elapsed = int(time.monotonic() - self.data_updated_at)
        for bay_id, number, seconds in self.active_display:
            number_label, countdown_label = self.rows[bay_id]
            if number == "TUTUP":
                color = PUBLIC_CLOSED
            else:
                color = PUBLIC_OK
            number_label.configure(text=number, text_color=color)
            countdown = max(0, seconds - elapsed) if seconds is not None else None
            countdown_label.configure(
                text=f"Selesai Dalam: {fmt_countdown(countdown)}" if countdown is not None else ""
            )

        for index, label in enumerate(self.next_rows):
            if index < len(self.waiting_display):
                customer, seconds = self.waiting_display[index]
                countdown = fmt_wait_eta(seconds - elapsed) if seconds is not None else "-"
                label.configure(
                    text=f"{customer.number:<7}{customer.kendaraan} - "
                         f"{customer.plat:<12}       Dipanggil Dalam: {countdown}"
                )
            else:
                label.configure(text="")

    def tick(self):
        self.update_text()
        self.tick_after_id = self.after(1000, self.tick)

    def close(self):
        if self.refresh_after_id is not None:
            self.after_cancel(self.refresh_after_id)
        if self.tick_after_id is not None:
            self.after_cancel(self.tick_after_id)
        self.destroy()


# ---------------------------------------------------------------- MAIN
def main():
    services = [
        Service("Ganti Oli", "GO", 20, 70000),
        Service("Servis Rutin", "SR", 30, 50000),
        Service("Penggantian Ban", "PB", 30, 90000),
        Service("Tune Up", "TU", 45, 110000),
        Service("Servis Berat", "SB", 120, 230000),
    ]
    manager = QueueManager(services)
    storage = Storage()
    
    storage.load(manager)
    root = ctk.CTk()
    apply_theme()
    AdminWindow(root, manager, storage)
    PublicDisplay(root, manager)
    root.mainloop()

if __name__ == "__main__":
    main()