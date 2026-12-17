"""Bộ kiểm thử đơn vị cho các service Publisher-Subscriber RabbitMQ."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from common import EXCHANGE_NAME, SHARED_QUEUE_NAME, declare_and_bind_queue
import dang_ky_service
from email_service import process_email_message
from hoc_phi_service import TuitionProcessor
from thong_ke_service import StatsProcessor
from tkb_service import ScheduleProcessor


class TestPublisherAndEmail(unittest.TestCase):
    def test_build_message_schema(self) -> None:
        msg = dang_ky_service.build_message(
            student_id="SV001",
            course_id="KTPM01",
            credits=3,
            message_id="MSG-999",
        )
        self.assertEqual(
            set(msg.keys()),
            {"message_id", "student_id", "course_id", "credits"},
        )
        self.assertEqual(msg["message_id"], "MSG-999")
        self.assertEqual(msg["student_id"], "SV001")
        self.assertEqual(msg["course_id"], "KTPM01")
        self.assertEqual(msg["credits"], 3)

    def test_process_email_message(self) -> None:
        msg = {
            "message_id": "MSG-001",
            "student_id": "SV001",
            "course_id": "KTPM01",
            "credits": 3,
        }
        text = process_email_message(msg)
        self.assertIn("Đã gửi email cho SV SV001", text)
        self.assertIn("KTPM01", text)
        self.assertIn("3 tín chỉ", text)
        self.assertIn("MSG-001", text)


class TestTuitionProcessor(unittest.TestCase):
    def test_no_dedup_double_charges(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "hoc_phi_state.json"
            processor = TuitionProcessor(
                price_per_credit=500_000,
                state_path=state_path,
                dedup=False,
            )
            msg = {
                "message_id": "MSG-001",
                "student_id": "SV001",
                "course_id": "KTPM01",
                "credits": 3,
            }
            res1 = processor.handle(msg)
            res2 = processor.handle(msg)

            self.assertFalse(res1["duplicate"])
            self.assertEqual(res1["total"], 1_500_000)
            self.assertFalse(res2["duplicate"])
            self.assertEqual(res2["total"], 3_000_000)

    def test_dedup_idempotent_across_reloads(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "hoc_phi_state.json"
            processor1 = TuitionProcessor(
                price_per_credit=500_000,
                state_path=state_path,
                dedup=True,
            )
            msg = {
                "message_id": "MSG-001",
                "student_id": "SV001",
                "course_id": "KTPM01",
                "credits": 3,
            }
            res1 = processor1.handle(msg)
            self.assertEqual(res1["total"], 1_500_000)

            # Khởi tạo lại processor mới đọc từ file để chứng minh bền vững
            processor2 = TuitionProcessor(
                price_per_credit=500_000,
                state_path=state_path,
                dedup=True,
            )
            res2 = processor2.handle(msg)
            self.assertTrue(res2["duplicate"])
            self.assertEqual(res2["added_amount"], 0)
            self.assertEqual(res2["total"], 1_500_000)
            self.assertIn("BỎ QUA - TRÙNG", res2["output"])


class TestScheduleAndStats(unittest.TestCase):
    def test_schedule_adds_courses(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "tkb_state.json"
            processor = ScheduleProcessor(state_path=state_path)
            r1 = processor.handle(
                {"message_id": "M1", "student_id": "SV001", "course_id": "KTPM01", "credits": 3}
            )
            r2 = processor.handle(
                {"message_id": "M2", "student_id": "SV001", "course_id": "CSDL02", "credits": 3}
            )
            self.assertEqual(r1["courses"], ["KTPM01"])
            self.assertEqual(r2["courses"], ["KTPM01", "CSDL02"])
            self.assertIn("['KTPM01', 'CSDL02']", r2["output"])

    def test_stats_counts_unique_students_per_course(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            state_path = Path(tmpdir) / "thong_ke_state.json"
            processor = StatsProcessor(state_path=state_path)
            processor.handle(
                {"message_id": "M1", "student_id": "SV001", "course_id": "KTPM01", "credits": 3}
            )
            processor.handle(
                {"message_id": "M2", "student_id": "SV002", "course_id": "KTPM01", "credits": 3}
            )
            # Cùng SV001 gửi lại với message_id khác vẫn chỉ tính 2 SV duy nhất
            res = processor.handle(
                {"message_id": "M3", "student_id": "SV001", "course_id": "KTPM01", "credits": 3}
            )
            self.assertEqual(res["counts"], {"KTPM01": 2})
            self.assertIn("KTPM01: 2 SV", res["output"])


class TestQueueDeclarationModes(unittest.TestCase):
    def test_default_durable_queue(self) -> None:
        channel = MagicMock()
        actual = declare_and_bind_queue(channel, "q_email", shared=False, temp=False)
        self.assertEqual(actual, "q_email")
        channel.queue_declare.assert_called_once_with(queue="q_email", durable=True)
        channel.queue_bind.assert_called_once_with(exchange=EXCHANGE_NAME, queue="q_email")

    def test_shared_queue(self) -> None:
        channel = MagicMock()
        actual = declare_and_bind_queue(channel, "q_email", shared=True, temp=False)
        self.assertEqual(actual, SHARED_QUEUE_NAME)
        channel.queue_declare.assert_called_once_with(
            queue=SHARED_QUEUE_NAME, durable=True
        )
        channel.queue_bind.assert_called_once_with(
            exchange=EXCHANGE_NAME, queue=SHARED_QUEUE_NAME
        )

    def test_temp_queue(self) -> None:
        channel = MagicMock()
        channel.queue_declare.return_value.method.queue = "amq.gen-temp123"
        actual = declare_and_bind_queue(channel, "q_hoc_phi", shared=False, temp=True)
        self.assertEqual(actual, "amq.gen-temp123")
        channel.queue_declare.assert_called_once_with(
            queue="", exclusive=True, auto_delete=True
        )
        channel.queue_bind.assert_called_once_with(
            exchange=EXCHANGE_NAME, queue="amq.gen-temp123"
        )


if __name__ == "__main__":
    unittest.main()
