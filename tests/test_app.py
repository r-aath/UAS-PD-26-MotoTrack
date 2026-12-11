import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, quote, urlsplit
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import normalize_contact
from manager import QueueManager, fmt_countdown, fmt_eta, fmt_wait_eta
from models import (
    Bay,
    Customer,
    DIAMBIL,
    DIBATALKAN,
    DIKERJAKAN,
    FMT,
    SELESAI,
    TERDAFTAR,
    Service,
    wa_link,
)
from storage import Storage


FIXED_NOW = datetime(2026, 1, 15, 10, 0, 0)
FIXED_TIME = FIXED_NOW.strftime(FMT)
PHONE = "6281234567890"


def build_services():
    return [
        Service("Ganti Oli", "GO", 30, 70000),
        Service("Servis Rutin", "SR", 120, 50000),
        Service("Penggantian Ban", "PB", 45, 25000),
    ]


def customer_data(services, nama="Ari", hp=PHONE, plat="B1234CD"):
    return {
        "layanan": services,
        "nama": nama,
        "hp": hp,
        "kendaraan": "Motor",
        "plat": plat,
    }


class MotoTrackTestCase(unittest.TestCase):
    def setUp(self):
        self.services = build_services()
        self.manager = QueueManager(self.services)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        root = Path(self.temp_dir.name)
        self.storage = Storage(
            data_path=root / "state.json",
            log_path=root / "activity.log",
            exports=root / "exports",
            tickets=root / "tickets",
        )

    def add_customer(self, selected, **kwargs):
        return self.manager.add_customer(customer_data(selected, **kwargs))

    def set_created_at(self, customers, when=FIXED_NOW):
        timestamp = when.strftime(FMT)
        for customer in customers:
            customer.created_at = timestamp


class TestModels(MotoTrackTestCase):
    def test_service_fields_and_customer_defaults(self):
        service = self.manager.services["Ganti Oli"]
        self.assertEqual(
            (service.name, service.prefix, service.duration, service.price),
            ("Ganti Oli", "GO", 30, 70000),
        )

        customer = Customer("GO001", ["Ganti Oli"])
        self.assertEqual(customer.status, TERDAFTAR)
        self.assertEqual(customer.services, ["Ganti Oli"])
        self.assertEqual(customer.nama, "")
        self.assertEqual(customer.hp, "")
        self.assertEqual(customer.kendaraan, "")
        self.assertEqual(customer.plat, "")
        self.assertIsNone(customer.counter_id)
        self.assertIsNone(customer.called_at)
        self.assertIsNone(customer.done_at)

    def test_customer_serialization_round_trips_services(self):
        customer = Customer("GO001", ["Ganti Oli", "Servis Rutin"])
        restored = Customer.from_dict(customer.to_dict())
        self.assertEqual(restored.services, ["Ganti Oli", "Servis Rutin"])

    def test_legacy_customer_gets_optional_defaults(self):
        customer = Customer.from_dict({
            "number": "GO001",
            "service": "Ganti Oli",
        })
        self.assertEqual(customer.services, ["Ganti Oli"])
        self.assertEqual(customer.status, TERDAFTAR)
        self.assertEqual(customer.nama, "")
        self.assertEqual(customer.hp, "")
        self.assertEqual(customer.service_label(), "Ganti Oli")

        multi_service = Customer.from_dict({
            "number": "SR001",
            "services": ["Ganti Oli", "Servis Rutin"],
        })
        restored = Customer.from_dict(multi_service.to_dict())
        self.assertEqual(restored.services, ["Ganti Oli", "Servis Rutin"])
        self.assertEqual(restored.service_label(), "Ganti Oli, Servis Rutin")

    def test_wa_link_messages_and_url_encoding_by_status(self):
        cases = (
            (
                TERDAFTAR,
                ["Ganti Oli", "Servis Rutin"],
                "sudah terdaftar untuk layanan Ganti Oli, Servis Rutin",
            ),
            (DIKERJAKAN, ["Ganti Oli"], "sedang diproses di service bay 2"),
            (SELESAI, ["Ganti Oli"], "telah selesai diproses"),
        )
        for status, services, expected_text in cases:
            with self.subTest(status=status):
                customer = Customer(
                    "GO001",
                    services,
                    nama="Ari",
                    hp=PHONE,
                    kendaraan="Motor",
                    plat="B1234CD",
                    status=status,
                    counter_id=2,
                )
                link = wa_link(customer)
                parsed = urlsplit(link)
                message = parse_qs(parsed.query)["text"][0]
                self.assertEqual(parsed.scheme, "https")
                self.assertEqual(parsed.netloc, "wa.me")
                self.assertEqual(parsed.path, f"/{PHONE}")
                self.assertEqual(parsed.query, f"text={quote(message)}")
                self.assertIn(expected_text, message)


class TestPhoneValidation(MotoTrackTestCase):
    def test_normalize_contact_accepts_supported_phone_formats(self):
        cases = (
            ("0812-3456-7890", PHONE),
            ("81234567890", PHONE),
            (PHONE, PHONE),
            ("0812 3456-7890", PHONE),
        )
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(normalize_contact(raw), expected)

    def test_normalize_contact_rejects_invalid_strings(self):
        for raw in ("62812345", "628123456789012", "letters", ""):
            with self.subTest(raw=raw):
                self.assertIsNone(normalize_contact(raw))

    def test_normalize_contact_rejects_none_without_raising(self):
        self.assertIsNone(normalize_contact(None))


class TestQueueManager(MotoTrackTestCase):
    def test_ticket_numbers_increment_independently_for_each_prefix(self):
        first_oil = self.add_customer(["Ganti Oli"])
        first_routine = self.add_customer(["Servis Rutin"])
        second_oil = self.add_customer(["Ganti Oli"])
        first_ban = self.add_customer(["Penggantian Ban"])
        multi = self.add_customer(["Servis Rutin", "Ganti Oli"])

        self.assertEqual(
            [c.number for c in (
                first_oil, first_routine, second_oil, first_ban, multi
            )],
            ["GO001", "SR001", "GO002", "PB001", "SR002"],
        )
        self.assertEqual(len({c.number for c in self.manager.customers}), 5)
        self.assertEqual(multi.services, ["Servis Rutin", "Ganti Oli"])

    def test_add_customer_validation_preserves_manager_state_on_errors(self):
        with self.assertRaises(ValueError):
            self.add_customer([])
        with self.assertRaises(ValueError):
            self.add_customer(["not a service"])
        with self.assertRaises(ValueError):
            self.manager.add_customer(customer_data("Ganti Oli"))
        self.assertEqual(self.manager.customers, [])
        self.assertEqual(self.manager.seq, {})

        customer = self.add_customer([
            "Penggantian Ban", "Ganti Oli", "Penggantian Ban",
        ])
        self.assertEqual(customer.services, ["Penggantian Ban", "Ganti Oli"])
        self.assertEqual(customer.number, "PB001")

    def test_total_duration_sums_one_or_multiple_services(self):
        one = self.add_customer(["Penggantian Ban"])
        several = self.add_customer(["Ganti Oli", "Servis Rutin"])
        self.assertEqual(self.manager.total_duration(one), 45)
        self.assertEqual(self.manager.total_duration(several), 150)

    def test_call_next_is_fifo_and_handles_empty_busy_or_inactive_bays(self):
        first_bay, second_bay = self.manager.bays
        self.assertIsNone(self.manager.call_next(first_bay))

        first = self.add_customer(["Ganti Oli"])
        second = self.add_customer(["Servis Rutin"])
        with patch("manager.now_str", return_value=FIXED_TIME):
            self.assertIs(self.manager.call_next(first_bay), first)
            self.assertIsNone(self.manager.call_next(first_bay))
            self.assertIs(self.manager.call_next(second_bay), second)

        self.assertEqual(first.status, DIKERJAKAN)
        self.assertEqual(first.counter_id, first_bay.id)
        self.assertEqual(first.called_at, FIXED_TIME)
        self.assertEqual(second.status, DIKERJAKAN)
        self.assertEqual(second.counter_id, second_bay.id)
        self.assertEqual(second.called_at, FIXED_TIME)

        other_manager = QueueManager(self.services, n_bays=1)
        waiting = other_manager.add_customer(customer_data(["Ganti Oli"]))
        inactive_bay = other_manager.bays[0]
        inactive_bay.active = False
        self.assertIsNone(other_manager.call_next(inactive_bay))
        self.assertEqual(waiting.status, TERDAFTAR)

    def test_finish_sets_completion_and_frees_bay(self):
        bay = self.manager.bays[0]
        customer = self.add_customer(["Ganti Oli"])
        bay.current = customer
        customer.status = DIKERJAKAN

        with patch("manager.now_str", return_value=FIXED_TIME):
            self.assertIsNone(self.manager.finish(self.manager.bays[1]))
            self.assertIs(self.manager.finish(bay), customer)

        self.assertEqual(customer.status, SELESAI)
        self.assertEqual(customer.done_at, FIXED_TIME)
        self.assertIsNone(bay.current)

    def test_pickup_and_cancel_only_change_allowed_statuses(self):
        waiting = self.add_customer(["Ganti Oli"])
        working = self.add_customer(["Servis Rutin"])
        finished = self.add_customer(["Penggantian Ban"])
        picked_up = self.add_customer(["Ganti Oli"])
        working.status = DIKERJAKAN
        finished.status = SELESAI
        picked_up.status = DIAMBIL

        self.assertFalse(self.manager.cancel(working.number))
        self.assertFalse(self.manager.cancel(finished.number))
        self.assertFalse(self.manager.cancel(picked_up.number))
        self.assertTrue(self.manager.cancel(waiting.number))
        self.assertEqual(waiting.status, DIBATALKAN)

        self.manager.pickup(waiting.number)
        self.assertEqual(waiting.status, DIBATALKAN)
        self.manager.pickup(working.number)
        self.assertEqual(working.status, DIKERJAKAN)
        self.manager.pickup(finished.number)
        self.assertEqual(finished.status, DIAMBIL)
        self.manager.pickup(picked_up.number)
        self.assertEqual(picked_up.status, DIAMBIL)

    def test_waiting_and_wait_minutes_match_customer_status_and_timestamps(self):
        waiting = self.add_customer(["Ganti Oli"])
        working = self.add_customer(["Servis Rutin"])
        finished = self.add_customer(["Penggantian Ban"])
        canceled = self.add_customer(["Ganti Oli"])
        picked_up = self.add_customer(["Ganti Oli"])
        waiting.created_at = "2026-01-15 10:00:00"
        waiting.called_at = "2026-01-15 10:20:00"
        working.status = DIKERJAKAN
        finished.status = SELESAI
        canceled.status = DIBATALKAN
        picked_up.status = DIAMBIL

        self.assertEqual(waiting.wait_minutes(), 20)
        self.assertEqual(self.manager.waiting(), [waiting])

    def test_active_bays_excludes_inactive_bays(self):
        self.manager.bays[1].active = False
        self.assertEqual(self.manager.active_bays(), [self.manager.bays[0]])


class TestETA(MotoTrackTestCase):
    def test_eta_formatters_handle_none_zero_and_elapsed_values(self):
        self.assertEqual(fmt_eta(None), "-")
        self.assertEqual(fmt_eta(0), "0 mnt")
        self.assertEqual(fmt_eta(60), "1 jam 0 mnt")
        self.assertEqual(fmt_countdown(None), "-")
        self.assertEqual(fmt_countdown(-1), "00:00:00")
        self.assertEqual(fmt_countdown(3661), "01:01:01")
        self.assertEqual(fmt_wait_eta(None), "-")
        self.assertEqual(fmt_wait_eta(0), "Segera")
        self.assertEqual(fmt_wait_eta(61), "00:01:01")

    def test_one_empty_bay_queues_waiting_tickets_cumulatively(self):
        """Waiting ETAs are until each ticket starts, not until it finishes."""
        first = self.add_customer(["Ganti Oli"])
        second = self.add_customer(["Servis Rutin"])
        third = self.add_customer(["Penggantian Ban"])
        customers = [first, second, third]
        self.set_created_at(customers)

        etas = self.manager.compute_etas(
            customers, [Bay(1, "Bay 1")], now=FIXED_NOW
        )
        self.assertEqual(
            [etas[c.number] for c in customers],
            [0, 30 * 60, 150 * 60],
        )

    def test_two_empty_bays_schedule_waiters_in_parallel(self):
        first = self.add_customer(["Ganti Oli"])
        second = self.add_customer(["Servis Rutin"])
        third = self.add_customer(["Penggantian Ban"])
        customers = [first, second, third]
        self.set_created_at(customers)

        etas = self.manager.compute_etas(
            customers, [Bay(1, "Bay 1"), Bay(2, "Bay 2")], now=FIXED_NOW
        )
        self.assertEqual(
            [etas[c.number] for c in customers],
            [0, 0, 30 * 60],
        )

    def test_working_ticket_is_not_split_across_free_bays(self):
        customer = self.add_customer(["Servis Rutin"])
        customer.status = DIKERJAKAN
        customer.called_at = FIXED_TIME
        self.manager.bays[0].current = customer

        etas = self.manager.compute_etas(
            [customer], self.manager.bays, now=FIXED_NOW
        )
        self.assertEqual(etas[customer.number], 120 * 60)

    def test_working_eta_uses_elapsed_and_combined_service_duration(self):
        customer = self.add_customer(["Ganti Oli", "Servis Rutin"])
        customer.status = DIKERJAKAN
        customer.called_at = (FIXED_NOW - timedelta(minutes=25)).strftime(FMT)
        self.manager.bays[0].current = customer

        waiting = self.add_customer(["Ganti Oli", "Servis Rutin"])
        next_waiting = self.add_customer(["Penggantian Ban"])
        waiting.created_at = (FIXED_NOW - timedelta(minutes=5)).strftime(FMT)
        next_waiting.created_at = (FIXED_NOW - timedelta(minutes=1)).strftime(FMT)
        etas = self.manager.compute_etas(
            [customer, waiting, next_waiting],
            [self.manager.bays[0]],
            now=FIXED_NOW,
        )
        self.assertEqual(etas[customer.number], 125 * 60)
        self.assertEqual(etas[waiting.number], 125 * 60)
        self.assertEqual(etas[next_waiting.number], 275 * 60)

        customer.called_at = (FIXED_NOW - timedelta(minutes=200)).strftime(FMT)
        etas = self.manager.compute_etas(
            [customer, waiting, next_waiting],
            [self.manager.bays[0]],
            now=FIXED_NOW,
        )
        self.assertEqual(etas[customer.number], 0)

    def test_closing_bays_increases_wait_and_no_active_bay_has_no_wait_eta(self):
        first = self.add_customer(["Ganti Oli"])
        second = self.add_customer(["Servis Rutin"])
        third = self.add_customer(["Penggantian Ban"])
        customers = [first, second, third]
        self.set_created_at(customers)
        bays = [Bay(1, "Bay 1"), Bay(2, "Bay 2")]

        parallel = self.manager.compute_etas(customers, bays, now=FIXED_NOW)
        bays[1].active = False
        one_open = self.manager.compute_etas(customers, bays, now=FIXED_NOW)
        self.assertEqual(parallel[third.number], 30 * 60)
        self.assertEqual(one_open[third.number], 150 * 60)

        bays[0].active = False
        closed = self.manager.compute_etas(customers, bays, now=FIXED_NOW)
        self.assertIsNone(closed[third.number])
        self.manager.bays = bays
        self.assertIsNone(self.manager.eta(third))

    def test_completed_cancelled_and_picked_up_tickets_have_no_eta(self):
        completed = self.add_customer(["Ganti Oli"])
        canceled = self.add_customer(["Servis Rutin"])
        picked_up = self.add_customer(["Penggantian Ban"])
        completed.status = SELESAI
        canceled.status = DIBATALKAN
        picked_up.status = DIAMBIL

        etas = self.manager.compute_etas(
            [completed, canceled, picked_up], self.manager.bays, now=FIXED_NOW
        )
        self.assertEqual(
            [etas[c.number] for c in (completed, canceled, picked_up)],
            [None, None, None],
        )

    def test_eta_returns_minutes_until_waiting_ticket_starts(self):
        first = self.add_customer(["Ganti Oli"])
        target = self.add_customer(["Servis Rutin", "Penggantian Ban"])
        self.set_created_at([first, target])

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return FIXED_NOW

        self.manager.bays = [Bay(1, "Bay 1")]
        with patch("manager.datetime", FrozenDateTime):
            self.assertEqual(self.manager.eta(target), 30)


class TestStorage(MotoTrackTestCase):
    def test_save_and_load_restores_sequence_bays_and_working_ticket(self):
        working = self.add_customer(["Ganti Oli", "Servis Rutin"])
        waiting = self.add_customer(["Penggantian Ban"])
        working.status = DIKERJAKAN
        working.called_at = FIXED_TIME
        working.counter_id = 1
        self.manager.bays[0].current = working
        self.manager.bays[1].active = False

        self.storage.save(self.manager)
        restored = QueueManager(self.services)
        self.storage.load(restored)

        self.assertEqual(restored.seq, self.manager.seq)
        self.assertEqual(
            [customer.to_dict() for customer in restored.customers],
            [customer.to_dict() for customer in self.manager.customers],
        )
        self.assertEqual(restored.bays[0].current.number, working.number)
        self.assertIsNone(restored.bays[1].current)
        self.assertFalse(restored.bays[1].active)

    def test_load_missing_file_leaves_manager_unchanged(self):
        before_seq = self.manager.seq.copy()
        self.storage.load(self.manager)
        self.assertEqual(self.manager.seq, before_seq)
        self.assertEqual(self.manager.customers, [])

    def test_load_legacy_state_and_save_services_list(self):
        state_path = Path(self.temp_dir.name) / "state.json"
        state_path.write_text(json.dumps({
            "customers": [{"number": "GO001", "service": "Ganti Oli"}],
            "bays": [],
        }), encoding="utf-8")

        self.storage.load(self.manager)
        self.assertEqual(self.manager.customers[0].services, ["Ganti Oli"])
        self.storage.save(self.manager)
        saved = json.loads(state_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["customers"][0]["services"], ["Ganti Oli"])
        self.assertNotIn("service", saved["customers"][0])

    def test_load_corrupt_or_empty_json_preserves_original_file(self):
        state_path = Path(self.temp_dir.name) / "state.json"
        for contents in ("{not json", ""):
            with self.subTest(contents=contents):
                state_path.write_text(contents, encoding="utf-8")
                self.storage.load(self.manager)
                self.assertEqual(
                    state_path.read_text(encoding="utf-8"),
                    contents,
                )
                self.assertEqual(self.manager.customers, [])

    def test_save_leaves_no_temporary_file(self):
        self.add_customer(["Ganti Oli"])
        self.storage.save(self.manager)
        files = list(Path(self.temp_dir.name).iterdir())
        self.assertTrue((Path(self.temp_dir.name) / "state.json").exists())
        self.assertFalse(any(path.suffix == ".tmp" for path in files))

    def test_clear_removes_state_and_log_files(self):
        self.storage.save(self.manager)
        with patch("storage.now_str", return_value=FIXED_TIME):
            self.storage.log("EVENT", "GO001", "detail")
        state_path = Path(self.temp_dir.name) / "state.json"
        log_path = Path(self.temp_dir.name) / "activity.log"
        self.assertTrue(state_path.exists())
        self.assertTrue(log_path.exists())

        self.storage.clear()
        self.assertFalse(state_path.exists())
        self.assertFalse(log_path.exists())

    def test_activity_log_appends_formatted_lines_without_customer_phone(self):
        first = self.add_customer(["Ganti Oli"])
        with patch("storage.now_str", return_value=FIXED_TIME):
            self.storage.log("ADD", first.number, first.plat)
            self.storage.log("DONE", first.number, "Bay 1")

        lines = self.storage.read_log()
        time_only = FIXED_TIME.split()[1]
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            lines,
            [
                f"{time_only} | ADD | {first.number} | {first.plat}\n",
                f"{time_only} | DONE | {first.number} | Bay 1\n",
            ],
        )
        self.assertNotIn(first.hp, "".join(lines))

    def test_read_log_returns_last_lines_and_empty_when_missing(self):
        self.assertEqual(self.storage.read_log(), [])
        with patch("storage.now_str", return_value=FIXED_TIME):
            for index in range(35):
                self.storage.log("EVENT", str(index), "")
        self.assertEqual(
            [line.split(" | ")[2] for line in self.storage.read_log()],
            [str(index) for index in range(5, 35)],
        )

    def test_ticket_export_path_and_text_fields(self):
        customer = self.add_customer([
            "Ganti Oli", "Servis Rutin", "Penggantian Ban",
        ])
        customer.services = [
            "Ganti Oli", "Servis Rutin", "Pembersihan Mesin Kendaraan",
        ]
        customer.created_at = FIXED_TIME
        text = self.storage.ticket_content(customer, 145000)

        self.assertTrue(all(len(line) <= 32 for line in text.splitlines()))
        self.assertIn(customer.number, text)
        self.assertIn(customer.nama, text)
        self.assertIn(customer.plat, text)
        self.assertIn(customer.kendaraan, text)
        self.assertIn("BIAYA      : Rp 145.000", text)
        service_lines = [
            line for line in text.splitlines()
            if "LAYANAN" in line or line.startswith("             ")
        ]
        self.assertEqual(service_lines[:4], [
            "LAYANAN    : Ganti Oli",
            "             Servis Rutin",
            "             Pembersihan Mesin",
            "             Kendaraan",
        ])

        with patch("storage.now_str", return_value=FIXED_TIME):
            ticket_path = self.storage.export_ticket(customer, 145000)
        expected = (
            Path(self.temp_dir.name)
            / "tickets"
            / FIXED_NOW.strftime("%Y-%m-%d")
            / f"{customer.number}.txt"
        )
        self.assertEqual(Path(ticket_path), expected)
        self.assertTrue(expected.is_file())
        self.assertEqual(expected.read_text(encoding="utf-8"), text)

    def test_csv_headers_encoding_rows_and_overwrite_behavior(self):
        first = self.add_customer(["Ganti Oli", "Servis Rutin"])
        second = self.add_customer(["Penggantian Ban"])
        self.assertIsNone(self.storage.export_csv(self.manager))

        export_files = list((Path(self.temp_dir.name) / "exports").glob("*.csv"))
        self.assertEqual(len(export_files), 1)
        export_path = export_files[0]
        self.assertTrue(export_path.read_bytes().startswith(b"\xef\xbb\xbf"))
        with export_path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file))

        self.assertEqual(
            rows[0],
            [
                "Kode", "Nama", "HP", "Kendaraan", "Plat", "Layanan",
                "Total Menit", "Status", "Waktu Daftar", "Waktu Panggil",
                "Waktu Selesai",
            ],
        )
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1][5], "Ganti Oli; Servis Rutin")
        self.assertEqual(rows[1][6], "150")
        self.assertEqual(rows[2][5], "Penggantian Ban")
        self.assertEqual(rows[2][6], "45")

        self.assertIsNone(self.storage.export_csv(self.manager))
        with export_path.open(encoding="utf-8-sig", newline="") as file:
            self.assertEqual(len(list(csv.reader(file))), 3)
        self.assertIn(first.number, export_path.read_text(encoding="utf-8-sig"))
        self.assertIn(second.number, export_path.read_text(encoding="utf-8-sig"))

    def test_csv_with_no_customers_contains_header_only_and_returns_none(self):
        self.assertIsNone(self.storage.export_csv(self.manager))
        export_path = next(
            (Path(self.temp_dir.name) / "exports").glob("*.csv")
        )
        with export_path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file))
        self.assertEqual(len(rows), 1)


class TestIntegration(MotoTrackTestCase):
    def test_register_service_bays_finish_cancel_persist_export_and_log(self):
        first = self.add_customer(["Ganti Oli", "Servis Rutin"])
        second = self.add_customer(["Penggantian Ban"])
        third = self.add_customer(["Ganti Oli"])
        self.assertEqual([first.number, second.number, third.number],
                         ["GO001", "PB001", "GO002"])

        with patch("manager.now_str", return_value=FIXED_TIME):
            self.assertIs(self.manager.call_next(self.manager.bays[0]), first)
            self.assertIs(self.manager.call_next(self.manager.bays[1]), second)
            self.assertIs(self.manager.finish(self.manager.bays[0]), first)
        self.manager.pickup(first.number)
        self.assertTrue(self.manager.cancel(third.number))

        with patch("storage.now_str", return_value=FIXED_TIME):
            for action, customer, detail in (
                ("ADD", first, first.plat),
                ("ADD", second, second.plat),
                ("ADD", third, third.plat),
                ("CALL", first, "Bay 1"),
                ("CALL", second, "Bay 2"),
                ("DONE", first, "Bay 1"),
                ("PICKUP", first, ""),
                ("CANCEL", third, ""),
            ):
                self.storage.log(action, customer.number, detail)

        self.storage.save(self.manager)
        restored = QueueManager(self.services)
        self.storage.load(restored)
        self.assertEqual(
            [customer.to_dict() for customer in restored.customers],
            [customer.to_dict() for customer in self.manager.customers],
        )
        self.assertEqual(restored.seq, self.manager.seq)
        self.assertEqual(restored.bays[1].current.number, second.number)
        self.assertEqual(restored.customers[0].status, DIAMBIL)
        self.assertEqual(restored.customers[2].status, DIBATALKAN)

        self.assertIsNone(self.storage.export_csv(restored))
        multi_service_price = sum(
            restored.services[name].price for name in first.services
        )
        ticket_path = self.storage.export_ticket(
            restored.customers[0], multi_service_price
        )
        self.assertTrue(Path(ticket_path).is_file())
        self.assertIn(
            "Rp 120.000",
            Path(ticket_path).read_text(encoding="utf-8"),
        )

        actions = [
            line.split(" | ")[1] for line in self.storage.read_log()
        ]
        self.assertEqual(
            actions,
            ["ADD", "ADD", "ADD", "CALL", "CALL", "DONE", "PICKUP", "CANCEL"],
        )
        log_text = "".join(self.storage.read_log())
        self.assertNotIn(PHONE, log_text)

# class TestResult(unittest.TextTestResult):
#     def addSuccess(self, test):
#         super().addSuccess(test)
#         self.stream.writeln(f"[PASS] {test._testMethodName} - {test.shortDescription() or ''}")
#     def addFailure(self, test, err):
#         super().addFailure(test, err)
#         self.stream.writeln(f"[FAIL] {test._testMethodName} - {err[1]}")

# class TestRunner(unittest.TextTestRunner):
#     resultclass = TestResult


if __name__ == "__main__":
    # unittest.main(testRunner=TestRunner(verbosity=1))
    unittest.main(verbosity=2)
