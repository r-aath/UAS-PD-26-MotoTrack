from datetime import datetime
from urllib.parse import quote
import re

FMT = "%Y-%m-%d %H:%M:%S"
TERDAFTAR, DIKERJAKAN, SELESAI, DIAMBIL, DIBATALKAN = (
    "Terdaftar", "Dikerjakan", "Selesai", "Diambil", "Dibatalkan")
WA_TEMPLATES = {
    "Terdaftar": "Halo {nama}, {kendaraan} ({plat}) sudah terdaftar untuk layanan {service}. "
                  "Silakan tunggu hingga dipanggil.",
    "Dikerjakan": "Halo {nama}, {kendaraan} ({plat}) sedang diproses di service bay {bay}. "
                  "Mohon ditunggu.",
    "Selesai": "Halo {nama}, {kendaraan} ({plat}) telah selesai diproses. "
               "Silakan ambil kendaraan Anda.",
    "Diambil": "Halo {nama}, {kendaraan} ({plat}) telah diambil. "
                "Terima kasih telah menggunakan layanan kami.",
    "Dibatalkan": "Halo {nama}, {kendaraan} ({plat}) telah dibatalkan. "
                  "Jika ada pertanyaan, silakan hubungi kami.",
}

def normalize_contact(raw):
        """0812-3456-7890 -> 6281234567890. None kalau format salah."""
        if raw is None:
            return None
        digits = re.sub(r"\D", "", raw)
        if digits.startswith("0"):
            digits = "62" + digits[1:]
        elif digits.startswith("8"):
            digits = "62" + digits
        return digits if re.fullmatch(r"628\d{8,11}", digits) else None

def now_str():
    return datetime.now().strftime(FMT)

def wa_link(c):
    if c is None:
        return None
    customer = c.to_dict() if isinstance(c, Customer) else c
    template = WA_TEMPLATES.get(customer['status'])
    if not template:
        return None
    if isinstance(c, Customer):
        service_label = c.service_label()
    else:
        services = customer.get("services", customer.get("service", []))
        if isinstance(services, str):
            services = [services]
        service_label = ", ".join(services)
    msg = template.format(
        nama=customer['nama'],
        kendaraan=customer['kendaraan'],
        plat=customer['plat'],
        service=service_label,
        bay=customer['counter_id'],
    )
    return f"https://wa.me/{customer['hp']}?text={quote(msg)}"

class Service:
    def __init__(self, name, prefix, duration, price):
        self.name = name       
        self.prefix = prefix    
        self.duration = duration
        self.price = price

class Customer:
    def __init__(self, number, services, nama="", hp="", kendaraan="", plat="", created_at=None, status=TERDAFTAR,
                 counter_id=None, called_at=None, done_at=None):
        self.number = number
        self.services = [services] if isinstance(services, str) else list(services)
        self.nama = nama
        self.hp = hp
        self.kendaraan = kendaraan
        self.plat = plat
        self.created_at = created_at or now_str()
        self.status = status
        self.counter_id = counter_id
        self.called_at = called_at
        self.done_at = done_at

    def set_status(self, new_status):
        self.status = new_status

    def to_dict(self):
        data = self.__dict__.copy()
        data["services"] = self.services.copy()
        return data

    @classmethod
    def from_dict(cls, d):
        data = d.copy()
        if "services" not in data:
            data["services"] = [data.pop("service")]
        else:
            data.pop("service", None)
            if isinstance(data["services"], str):
                data["services"] = [data["services"]]
        return cls(**data)

    def service_label(self):
        return ", ".join(self.services)

    def wait_minutes(self):
        if self.called_at:
            a = datetime.strptime(self.created_at, FMT)
            b = datetime.strptime(self.called_at, FMT)
            return (b - a).total_seconds() / 60
        return None

class Bay:
    def __init__(self, cid, name, active=True):
        self.id = cid
        self.name = name
        self.active = active
        self.current = None