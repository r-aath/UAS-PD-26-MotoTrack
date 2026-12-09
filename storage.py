from datetime import datetime
from pathlib import Path
import textwrap
import json, os, csv
from models import Customer, now_str, TERDAFTAR, DIKERJAKAN, SELESAI 

DATA_FILE = "data/state.json"
LOG_FILE = "data/activity.log"
EXPORTS_DIR = Path("exports")
TICKETS_DIR = Path("tickets")

# ---------------------------------------------------------------- STORAGE CRUD
class Storage:
    def __init__(self, data_path=DATA_FILE, log_path=LOG_FILE, exports=EXPORTS_DIR, tickets=TICKETS_DIR):
        self.data_path = data_path
        self.log_path = log_path
        self.exports_dir = exports
        self.tickets_dir = tickets

    def save(self, m):
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        data = {
            "seq": m.seq,
            "customers": [c.to_dict() for c in m.customers],
            "bays": [{"id": c.id, "name": c.name, "active": c.active} for c in m.bays],
        }
        temp = f"{self.data_path}.tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        os.replace(temp, self.data_path)

    def load(self, m):
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        if not os.path.exists(self.data_path):
            return
        try:
            with open(self.data_path, encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return
        m.seq = data.get("seq", {})
        m.customers = [Customer.from_dict(d) for d in data.get("customers", [])]
        for cd in data.get("bays", []):
            for c in m.bays:
                if c.id == cd["id"]:
                    c.active = cd["active"]
        for cust in m.customers:
            if cust.status == DIKERJAKAN and cust.counter_id is not None:
                for c in m.bays:
                    if c.id == cust.counter_id:
                        c.current = cust

    def log(self, action, number, detail=""):
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"{now_str()[11:]} | {action} | {number} | {detail}\n")

    def read_log(self, n=10):
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        if not os.path.exists(self.log_path):
            return []
        with open(self.log_path, encoding="utf-8") as f:
            return f.readlines()[-n:]

    def ticket_content(self, customer, price):
        tanggal = datetime.strptime(customer.created_at, "%Y-%m-%d %H:%M:%S").strftime("%d %b %Y %H:%M")
        no_hp = "0" + customer.hp[2:] if customer.hp.startswith("62") else customer.hp
        no_hp = "-".join([no_hp[i:i + 4] for i in range(0, len(no_hp), 4)])
        biaya = f"Rp {price:,}".replace(",", ".")
        service_lines = []
        for index, service in enumerate(customer.services):
            prefix = "LAYANAN    : " if index == 0 else " " * 13
            wrapped = textwrap.wrap(service, width=32 - len(prefix)) or [""]
            service_lines.extend(prefix + line for line in wrapped)
        services_text = "\n".join(service_lines)
        return (
            "================================\n"
            "         BENGKEL RAR\n"        
            "================================\n"
            f"NO ANTREAN : {customer.number}\n"
            f"TANGGAL    : {tanggal}\n"
            "--------------------------------\n"
            f"PELANGGAN  : {customer.nama}\n"
            f"NO HP      : {no_hp}\n"
            f"KENDARAAN  : {customer.kendaraan}\n"
            f"PLAT       : {customer.plat}\n"
            f"{services_text}\n"
            f"BIAYA      : {biaya}\n"
            "--------------------------------\n"
            "     Simpan nota ini untuk\n"
            "     pengambilan kendaraan\n"
            "================================\n"
            "      powered by MotoTrack\n"
            "================================\n"
        )

    def export_ticket(self, customer, price):
        os.makedirs(self.tickets_dir, exist_ok=True)
        date = customer.created_at.split(" ")[0]
        ticket_path = os.path.join(self.tickets_dir, date, f"{customer.number}.txt")
        os.makedirs(os.path.dirname(ticket_path), exist_ok=True)
        with open(ticket_path, "w", encoding="utf-8") as f:
            f.write(self.ticket_content(customer, price))
        return ticket_path
    
    def export_csv(self, m):
        os.makedirs(self.exports_dir, exist_ok=True)
        customer = [c for c in m.customers]
        today = now_str().split(" ")[0]
        recap_path = os.path.join(self.exports_dir, f"recap_{today}.csv")
    
        cols = ["Kode", "Nama", "HP", "Kendaraan", "Plat", "Layanan", "Total Menit", "Status", "Waktu Daftar", "Waktu Panggil", "Waktu Selesai"]
        with open(recap_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for c in customer:
                w.writerow([
                    c.number, c.nama, c.hp, c.kendaraan, c.plat,
                    "; ".join(c.services), m.total_duration(c), c.status,
                    c.created_at.split(" ")[1],
                    c.called_at.split(" ")[1] if c.called_at else "",
                    c.done_at.split(" ")[1] if c.done_at else "",
                ])

    def clear(self):
        if os.path.exists(self.data_path):
            os.remove(self.data_path)
        if os.path.exists(self.log_path):
            os.remove(self.log_path)

if __name__ == "__main__":
    from types import SimpleNamespace

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)
    customers = [SimpleNamespace(**c) for c in data.get('customers', [])]

    done = [c for c in customers if c.status == SELESAI]
    waiting = [c for c in customers if c.status == TERDAFTAR]

    print("\n---- Storage Module ---")
    print(f"Total Pelanggan: {len(customers)}")
    print(f"Jumlah Loket: {len(data.get('bays', []))}")
    print(f"Loket aktif: {[c['name']for c in data.get('bays', [])]}")