"""Subscriber 1: Chương trình Email gửi xác nhận đăng ký môn."""

from __future__ import annotations

import argparse
from typing import Any

from common import run_subscriber, setup_console_utf8

DEFAULT_QUEUE = "q_email"


def process_email_message(msg: dict[str, Any]) -> str:
    """Định dạng thông báo gửi email xác nhận cho sinh viên."""
    return (
        f"[EMAIL] Đã gửi email cho SV {msg['student_id']}: "
        f"Xác nhận đăng ký môn {msg['course_id']} ({msg['credits']} tín chỉ) "
        f"| message_id={msg['message_id']}"
    )


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Subscriber Email - nhận thông báo đăng ký môn và in xác nhận gửi email"
    )
    parser.add_argument(
        "--shared-queue",
        action="store_true",
        help="Đọc chung hàng đợi q_chung với các subscriber khác (mô phỏng Câu 2)",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    def handle_message(msg: dict[str, Any]) -> None:
        print(process_email_message(msg))

    run_subscriber(
        service_label="Email (Subscriber)",
        default_queue=DEFAULT_QUEUE,
        on_message=handle_message,
        shared=args.shared_queue,
    )


if __name__ == "__main__":
    main()
