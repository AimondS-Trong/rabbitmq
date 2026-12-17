"""Tiện ích xóa dữ liệu trạng thái cục bộ và hàng đợi RabbitMQ giữa các kịch bản demo."""

from __future__ import annotations

import argparse

from common import (
    DATA_DIR,
    SHARED_QUEUE_NAME,
    connect_rabbitmq,
    setup_console_utf8,
)

DEMO_QUEUES = [
    "q_email",
    "q_hoc_phi",
    "q_tkb",
    "q_thong_ke",
    SHARED_QUEUE_NAME,
]


def clear_local_data() -> int:
    """Xóa toàn bộ file JSON trạng thái trong thư mục data/."""
    if not DATA_DIR.exists():
        return 0
    removed = 0
    for path in DATA_DIR.glob("*.json"):
        path.unlink()
        print(f"[DATA] Đã xóa {path.name}")
        removed += 1
    return removed


def delete_rabbitmq_queues() -> None:
    """Xóa các hàng đợi demo trên RabbitMQ để làm sạch trước kịch bản mới."""
    connection, channel = connect_rabbitmq()
    try:
        for queue_name in DEMO_QUEUES:
            channel.queue_delete(queue=queue_name)
            print(f"[RABBITMQ] Đã xóa (nếu tồn tại) queue: {queue_name}")
    finally:
        if connection.is_open:
            connection.close()


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Làm sạch dữ liệu trạng thái JSON và tùy chọn xóa queue trên RabbitMQ"
    )
    parser.add_argument(
        "--rabbitmq",
        action="store_true",
        help="Xóa luôn các queue demo (q_email, q_hoc_phi, q_tkb, q_thong_ke, q_chung) trên RabbitMQ",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    removed = clear_local_data()
    print(f"Đã dọn {removed} file dữ liệu cục bộ trong {DATA_DIR}.")

    if args.rabbitmq:
        delete_rabbitmq_queues()
        print("Đã làm sạch toàn bộ queue demo trên RabbitMQ.")


if __name__ == "__main__":
    main()
