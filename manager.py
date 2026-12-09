from datetime import datetime, timedelta
from math import ceil
from models import Customer, Bay, now_str, TERDAFTAR, DIKERJAKAN, SELESAI, DIAMBIL, DIBATALKAN, FMT

def fmt_eta(minutes):
    if minutes is None:
        return "-"
    h, m = divmod(minutes, 60)
    return f"{h} jam {m} mnt" if h else f"{m} mnt"

def fmt_countdown(seconds):
    if seconds is None:
        return "-"
    seconds = max(0, seconds)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"

def fmt_wait_eta(seconds):
    if seconds is None:
        return "-"
    if seconds <= 0:
        return "Segera"
    return fmt_countdown(seconds)

# ---------------------------------------------------------------- QUEUE LOGIC
class QueueManager:
    def __init__(self, services, n_bays=2):
        self.services = {s.name: s for s in services}
        self.bays = [Bay(i + 1, f"Bay {i + 1}") for i in range(n_bays)]
        self.customers = []   
        self.seq = {}       

    def add_customer(self, data):
        """data = hasil RegistrationForm.result (dict)."""
        selected = data.get("layanan")
        if not isinstance(selected, list) or not selected:
            raise ValueError("Pilih minimal satu layanan.")
        service_names = []
        for name in selected:
            if not isinstance(name, str) or name not in self.services:
                raise ValueError(f"Layanan tidak dikenal: {name}")
            if name not in service_names:
                service_names.append(name)

        svc = self.services[service_names[0]]
        n = self.seq.get(svc.prefix, 0) + 1
        self.seq[svc.prefix] = n
        c = Customer(
            number=f"{svc.prefix}{n:03d}",
            services=service_names,
            nama=data["nama"],
            hp=data["hp"],
            kendaraan=data["kendaraan"],
            plat=data["plat"],
        )
        self.customers.append(c)
        return c
    
    def call_next(self, bay):
        """Loket memanggil antrean waiting paling awal (FIFO)."""
        if not bay.active or bay.current is not None:
            return None
        for c in self.customers:
            if c.status == TERDAFTAR:
                c.status = DIKERJAKAN
                c.counter_id = bay.id
                c.called_at = now_str()
                bay.current = c
                return c
        return None

    def finish(self, bay):
        c = bay.current
        if c:
            c.status = SELESAI
            c.done_at = now_str()
            bay.current = None
        return c

    def cancel(self, number):
        for c in self.customers:
            if c.number == number and c.status == TERDAFTAR:
                c.status = DIBATALKAN
                return True
        return False

    def pickup(self, number):
        for c in self.customers:
            if c.number == number and c.status == SELESAI:
                c.status = DIAMBIL
        return None
    
    def waiting(self):
        return [c for c in self.customers if c.status == TERDAFTAR]

    def active_bays(self):
        return [b for b in self.bays if b.active]

    def _remaining(self, c):
        elapsed = (datetime.now() - datetime.strptime(c.called_at, FMT)).total_seconds() / 60
        return max(0, self.total_duration(c) - elapsed)

    def _remaining_seconds(self, customer, now):
        duration = self.total_duration(customer) * 60
        if not customer.called_at:
            return duration
        elapsed = (now - datetime.strptime(customer.called_at, FMT)).total_seconds()
        return max(0, duration - elapsed)

    def total_duration(self, customer):
        return sum(self.services[name].duration for name in customer.services)

    def compute_etas(self, customers, counters, now=None):
        if now is None:
            now = datetime.now()

        etas: dict[str, int | None] = {customer.number: None for customer in customers}
        for customer in customers:
            if customer.status == DIKERJAKAN:
                etas[customer.number] = ceil(self._remaining_seconds(customer, now))

        waiting = sorted(
            (customer for customer in customers if customer.status == TERDAFTAR),
            key=lambda customer: customer.created_at,
        )
        if not waiting:
            return etas

        first_waiting_at = datetime.strptime(waiting[0].created_at, FMT)
        counters = [counter for counter in counters if counter.active]
        loads = []
        for counter in counters:
            if counter.current:
                current = counter.current
                if current.called_at:
                    available_at = datetime.strptime(current.called_at, FMT)
                    available_at += timedelta(minutes=self.total_duration(current))
                else:
                    available_at = now + timedelta(minutes=self.total_duration(current))
            else:
                available_at = first_waiting_at
            loads.append(available_at)

        # A waiting customer's ETA ends when its assigned bay becomes free.
        for customer in waiting:
            if not loads:
                break
            bay_index = loads.index(min(loads))
            starts_at = max(loads[bay_index], datetime.strptime(customer.created_at, FMT))
            etas[customer.number] = max(0, ceil((starts_at - now).total_seconds()))
            loads[bay_index] = starts_at + timedelta(minutes=self.total_duration(customer))
        return etas

    def eta(self, customer):
        seconds = self.compute_etas(self.customers, self.bays).get(customer.number)
        return ceil(seconds / 60) if seconds is not None else None