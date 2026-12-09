from tkinter import ttk, messagebox
from ttkbootstrap.constants import *
import tkinter as tk
import ttkbootstrap as ttk
import customtkinter as ctk
import webbrowser
import time
from math import ceil
from datetime import datetime
from typing import Any
from models import Service, TERDAFTAR, DIAMBIL, DIBATALKAN, wa_link, normalize_contact
from storage import Storage
from manager import QueueManager, fmt_eta, fmt_countdown, fmt_wait_eta

# ---------------------------------------------------------------- GUI FORM
class RegistrationForm(tk.Toplevel):
    def __init__(self, parent, services):
        super().__init__(parent)
        self.title("Pendaftaran Kendaraan")
        self.resizable(False, False)
        self.transient(parent)       
        self.result = None            

        frm = ttk.Frame(self, padding=12)
        frm.pack()
        self.vars: dict[str, Any] = {k: tk.StringVar() for k in ("nama", "hp", "kendaraan", "plat")}
        self.vars["kendaraan"].set(["Motor", "Mobil"][0]) 

        ttk.Label(frm, text="Nama customer").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.vars["nama"], width=30).grid(row=0, column=1, pady=4)

        ttk.Label(frm, text="No HP (WA)").grid(row=1, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.vars["hp"], width=30).grid(row=1, column=1, pady=4)

        ttk.Label(frm, text="Kendaraan").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Combobox(frm, textvariable=self.vars["kendaraan"], values=["Motor", "Mobil"],
                     state="readonly", width=28).grid(row=2, column=1, pady=4)
        
        ttk.Label(frm, text="Plat nomor").grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(frm, textvariable=self.vars["plat"], width=30).grid(row=3, column=1, pady=4)
        
        ttk.Label(frm, text="Layanan").grid(row=4, column=0, sticky="nw", pady=4)
        service_frame = ttk.Frame(frm)
        service_frame.grid(row=4, column=1, sticky="w", pady=4)
        self.services = {service.name: service for service in services}
        self.service_vars = {}
        for row, service in enumerate(services):
            var = tk.BooleanVar(value=False)
            self.service_vars[service.name] = var
            ttk.Checkbutton(
                service_frame,
                text=f"{service.name} ({service.duration} menit)",
                variable=var,
                command=self.update_total_duration,
            ).grid(row=row, column=0, sticky="w")
        self.total_duration_var = tk.StringVar()
        ttk.Label(frm, textvariable=self.total_duration_var).grid(
            row=5, column=1, sticky="w")
        self.update_total_duration()

        btns = ttk.Frame(frm)
        btns.grid(row=6, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(btns, text="Batal", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(btns, text="Simpan", command=self.submit).pack(side="right")

        self.bind("<Escape>", lambda _: self.destroy())
        self.update_idletasks()        
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")
        self.grab_set()                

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

class ReceiptDialog(tk.Toplevel):
    def __init__(self, parent, ticket_text, ticket_path, question=None, on_confirm=None):
        super().__init__(parent)
        self.ticket_path = ticket_path
        self.on_confirm = on_confirm
        self.title("Struk Tiket" if question else "Tiket Pendaftaran")
        self.resizable(False, False)
        self.transient(parent)

        content = ttk.Frame(self, padding=12)
        content.pack(fill="both", expand=True)
        preview = tk.Text(content, width=34, height=18, wrap="none",
                          font=("Consolas", 10), state="normal")
        preview.insert("1.0", ticket_text)
        preview.config(state="disabled")
        preview.pack()

        if question:
            ttk.Label(content, text=question).pack(pady=(10, 4))

        buttons = ttk.Frame(content)
        buttons.pack(fill="x", pady=(8, 0))
        if question:
            ttk.Button(buttons, text="Ya", command=self.confirm).pack(side="right", padx=4)
        else:
            ttk.Button(buttons, text="Print", command=self.print_ticket).pack(side="right", padx=4)
        ttk.Button(buttons, text="Tidak", command=self.destroy).pack(side="right")

        self.bind("<Escape>", lambda _: self.destroy())
        self.grab_set()

    def confirm(self):
        if self.on_confirm:
            self.on_confirm()
        self.destroy()

    def print_ticket(self):
        # try:
        #     os.startfile(self.ticket_path, "print")
        # except (AttributeError, OSError) as exc:
        #     messagebox.showerror("Cetak Tiket", f"Tiket tidak dapat dicetak:\n{exc}", parent=self)
        #     return
        messagebox.showinfo("Cetak Tiket", f"Tiket berhasil dicetak di {self.ticket_path}", parent=self)
        self.destroy()

# ---------------------------------------------------------------- GUI ADMIN
class AdminWindow:
    def __init__(self, root, manager, storage):
        self.root, self.manager, self.storage = root, manager, storage
        root.title("Admin - Antrean")
        width = root.winfo_screenwidth()
        height = root.winfo_screenheight()
        root.geometry(f"{width}x{height}+0+0")
        root.state("zoomed")

        root.grid_rowconfigure(0, weight=1)
        root.grid_rowconfigure(1, weight=3)
        root.grid_rowconfigure(2, weight=2)
        root.grid_columnconfigure(0, weight=1)

        # atas: tambah pelanggan
        top = ttk.Frame(root, padding=8)
        top.grid(row=0, column=0, sticky="nsew")
        fill_frame = ttk.Frame(top, padding=8)
        fill_frame.pack(fill="x")

        # tengah: tabel antrean
        mid = ttk.Frame(root, padding=8)
        mid.grid(row=1, column=0, sticky="nsew")
        tree_frame = ttk.LabelFrame(mid, text="Antrean", padding=4)
        tree_frame.pack(side="left", fill="both", padx=8)
        action_buttons_frame = ttk.Frame(tree_frame, padding=8)
        action_buttons_frame.pack(side="top", fill="x", padx=0)
        ctk.CTkButton(action_buttons_frame, text="Daftarkan Kendaraan", corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", command=self.add).pack(side="left", anchor="s")
        ctk.CTkButton(action_buttons_frame, text="Batalkan", corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", command=lambda: self.cancel()).pack(side="right", padx=(8,0), anchor="s")
        ctk.CTkButton(action_buttons_frame, text="Update WA", corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", command=lambda: self.send_wa_update()).pack(side="right", padx=8, anchor="s")
        ctk.CTkButton(action_buttons_frame, text="Ambil", corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", command=lambda: self.pickup()).pack(side="right", padx=8, anchor="s")
        cols = ("kode", "kendaraan-plat", "layanan", "masuk", "status", "eta", "nama", "hp")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=10)
        for col, text, w in (("kode", "Kode", 65), ("kendaraan-plat", "Kendaraan-Plat", 160),
                             ("layanan", "Layanan", 210), ("masuk", "Masuk", 80), ("status", "Status", 100), ("eta", "ETA", 90), ("nama", "Nama", 65), ("hp", "HP", 120)):
            self.tree.heading(col, text=text)
            self.tree.column(col, width=w)
        self.tree.pack(side="top", fill="both", expand=True, padx=8, pady=8)
        ctk.CTkButton(tree_frame, text="Simpan Rekap CSV", height=30, corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#17ea8d", border_width=2, hover_color="#b6f0d7", command=self.export_csv).pack(side="bottom", anchor="se", padx=8, pady=8)

        log_frame = ttk.LabelFrame(mid, text="Log", padding=4)
        log_frame.pack(side="top", fill="both", expand=True, padx=8)
        self.log_text = tk.Text(log_frame, height=6, state="disabled", font=("Consolas", 9))
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)
        ctk.CTkButton(log_frame, text="Clear Data", height=30, corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#d9585c", border_width=2, hover_color="#f7c4c6", command=self.clear_data).pack(side="bottom", fill="x", padx=8, pady=8)


        # bawah: panel per bay (loop)
        bottom = ttk.Frame(root, padding=8)
        bottom.grid(row=2, column=0, sticky="nsew")
        self.bay_labels = {}
        for bay in manager.bays:
            box = ttk.LabelFrame(bottom, text=bay.name, padding=8)
            box.pack(side="left", expand=True, fill="both", padx=4)
            var = tk.BooleanVar(value=bay.active)
            ttk.Checkbutton(box, text="Aktif", variable=var, bootstyle="-round-toggle", command=lambda c=bay, v=var: self.toggle(c, v)).pack(side="top", anchor="ne")
            lbl = ttk.Label(box, text="-", font=("Arial", 30, "bold"))
            lbl.pack()
            self.bay_labels[bay.id] = lbl
            ctk.CTkButton(box, text="Panggil", height=30, corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", 
                       command=lambda c=bay: self.call(c)).pack(side="left", padx=2, fill="x", expand=True)
            ctk.CTkButton(box, text="Selesai", height=30, corner_radius=12, text_color="#303030", fg_color="#f2f2f2", border_color="#8b8b8b", border_width=2, hover_color="#CBCBCB", 
                       command=lambda c=bay: self.finish(c)).pack(side="left", padx=2, fill="x", expand=True)

        self.tick()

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
                self.storage.log("WA", c.number, c.status)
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
    def toggle(self, bay, var):
        bay.active = var.get()
        self.storage.log("TOGGLE", bay.name, "ACTIVE" if var.get() else "INACTIVE")
        self.after_action()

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
                done_at = c.done_at[11:16] if c.done_at else "—"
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
            self.bay_labels[bay.id].config(
                text=bay.current.number if bay.current else "-")

        self.tree.tag_configure("Terdaftar", foreground="#1e40af")
        self.tree.tag_configure("Dikerjakan", foreground="#b45309")
        self.tree.tag_configure("Selesai", foreground="#16a34a")
            
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", "".join(self.storage.read_log(10)))
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def tick(self):
        self.refresh()
        self.root.after(60000, self.tick)   # tiap 1 menit

# ---------------------------------------------------------------- GUI PUBLIC
class PublicDisplay(tk.Toplevel):
    def __init__(self, root, manager):
        super().__init__(root)
        self.manager = manager
        self.title("Layar Antrean")
        self.configure(bg="#111")
        self.geometry("800x500+50+50")
        self.bind("<F11>", lambda e: self.attributes("-fullscreen",
                                                      not self.attributes("-fullscreen")))
        tk.Label(self, text="SEDANG DILAYANI", font=("Arial", 28, "bold"),
                 fg="white", bg="#111").pack(pady=10)

        self.rows = {}
        for bay in manager.bays:
            row = tk.Frame(self, bg="#111")
            row.pack(fill="x", padx=40, pady=6)
            tk.Label(row, text=bay.name, font=("Arial", 32), fg="#aaa",
                     bg="#111", width=10, anchor="w").pack(side="left")
            display = tk.Frame(row, bg="#111")
            display.pack(side="right")
            num = tk.Label(display, text="-", font=("Arial", 60, "bold"), fg="#4ade80", bg="#111")
            num.pack(side="top", padx=(0, 0), anchor="e")
            countdown = tk.Label(display, text="", font=("Arial", 16, "bold"),
                                 fg="#facc15", bg="#111")
            countdown.pack(side="bottom", padx=(0, 0), anchor="e")
            self.rows[bay.id] = (num, countdown)

        self.next_label = tk.Label(self, text="Berikutnya:", font=("Arial", 22), fg="white", bg="#111")
        self.next_label.pack(side="top", pady=10, padx=40)
        self.next_rows = []
        for _ in range(5):
            label = tk.Label(self, text="", font=("Consolas", 22), fg="white", bg="#111")
            label.pack(anchor="w", padx=40)
            self.next_rows.append(label)

        self.active_display = []
        self.waiting_display = []
        self.data_updated_at = time.monotonic()
        self.refresh_after_id = None
        self.tick_after_id = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()
        self.tick()

    def refresh(self):
        self.data_updated_at = time.monotonic()
        now = datetime.now()
        eta_seconds = self.manager.compute_etas(
            self.manager.customers, self.manager.bays, now=now)
        self.active_display = []
        for bay in self.manager.bays:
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
            number_label.config(text=number)
            countdown = max(0, seconds - elapsed) if seconds is not None else None
            countdown_label.config(
                text=f"ETA: {fmt_countdown(countdown)}" if countdown is not None else ""
            )

        for index, label in enumerate(self.next_rows):
            if index < len(self.waiting_display):
                customer, seconds = self.waiting_display[index]
                countdown = fmt_wait_eta(seconds - elapsed) if seconds is not None else "-"
                label.config(
                    text=f"{customer.number:<7}{customer.kendaraan} - "
                         f"{customer.plat:<12}ETA: {countdown}"
                )
            else:
                label.config(text="")

    def tick(self):
        # Countdown ticks update labels only; data refresh runs separately.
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
    storage.log("START", "-", "PROGRAM START")
    
    root = tk.Tk()
    AdminWindow(root, manager, storage)
    PublicDisplay(root, manager)
    root.mainloop()

if __name__ == "__main__":
    main()