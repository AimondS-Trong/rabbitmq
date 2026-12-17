"""Các hàm và hằng số dùng chung cho bài thực hành Publisher-Subscriber với RabbitMQ."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Callable

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.exceptions import AMQPConnectionError

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "guest")

EXCHANGE_NAME = "dang_ky_mon"
SHARED_QUEUE_NAME = "q_chung"
DEFAULT_CREDIT_PRICE = 500_000
DATA_DIR = Path(__file__).resolve().parent / "data"


def setup_console_utf8() -> None:
    """Đảm bảo stdout/stderr trên Windows in đúng tiếng Việt UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def format_vnd(amount: int) -> str:
    """Định dạng số tiền VNĐ có dấu phẩy ngăn cách hàng nghìn."""
    return f"{amount:,} VND"


def connect_rabbitmq() -> tuple[pika.BlockingConnection, BlockingChannel]:
    """Kết nối tới RabbitMQ và khai báo fanout exchange bền vững."""
    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
    )
    try:
        connection = pika.BlockingConnection(params)
    except AMQPConnectionError as exc:
        print(
            f"[LỖI] Không thể kết nối RabbitMQ tại {RABBITMQ_HOST}:{RABBITMQ_PORT} ({exc}).\n"
            "Hãy mở Docker Desktop và chạy lệnh khởi tạo RabbitMQ:\n"
            "  docker run -d --name rabbit -p 5672:5672 -p 15672:15672 rabbitmq:4-management\n"
            "Hoặc nếu container đã tồn tại: docker start rabbit"
        )
        raise SystemExit(1) from exc

    channel = connection.channel()
    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="fanout",
        durable=True,
    )
    return connection, channel


def declare_and_bind_queue(
    channel: Any,
    queue_name: str,
    shared: bool = False,
    temp: bool = False,
) -> str:
    """Khai báo hàng đợi theo chế độ (durable riêng, shared, hoặc tạm) và gắn vào exchange."""
    if temp:
        result = channel.queue_declare(queue="", exclusive=True, auto_delete=True)
        actual_queue = result.method.queue
    elif shared:
        channel.queue_declare(queue=SHARED_QUEUE_NAME, durable=True)
        actual_queue = SHARED_QUEUE_NAME
    else:
        channel.queue_declare(queue=queue_name, durable=True)
        actual_queue = queue_name

    channel.queue_bind(exchange=EXCHANGE_NAME, queue=actual_queue)
    return actual_queue


def load_json_file(path: Path, default: Any) -> Any:
    """Đọc dữ liệu JSON từ file; trả về bản sao của default nếu chưa tồn tại hoặc lỗi."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        return json.loads(json.dumps(default))
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return json.loads(json.dumps(default))


def save_json_file(path: Path, data: Any) -> None:
    """Lưu dữ liệu JSON xuống đĩa với mã hóa UTF-8."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def describe_queue_mode(shared: bool, temp: bool) -> str:
    """Mô tả chế độ hàng đợi để hiển thị trên banner khởi động."""
    if temp:
        return "Tạm thời (exclusive=True, auto_delete=True - mất khi tắt)"
    if shared:
        return f"Dùng chung ({SHARED_QUEUE_NAME}, durable=True - cạnh tranh nhau nhận)"
    return "Riêng biệt & Bền vững (durable=True - giữ message khi tắt)"


def run_subscriber(
    service_label: str,
    default_queue: str,
    on_message: Callable[[dict[str, Any]], None],
    *,
    shared: bool = False,
    temp: bool = False,
    extra_info: list[str] | None = None,
) -> None:
    """Chạy vòng lặp lắng nghe RabbitMQ với manual ack và prefetch_count=1."""
    connection, channel = connect_rabbitmq()
    actual_queue = declare_and_bind_queue(
        channel,
        default_queue,
        shared=shared,
        temp=temp,
    )
    channel.basic_qos(prefetch_count=1)

    print("=" * 64)
    print(f"SERVICE   : {service_label}")
    print(f"Exchange  : {EXCHANGE_NAME} (fanout, durable=True)")
    print(f"Queue     : {actual_queue}")
    print(f"Chế độ    : {describe_queue_mode(shared=shared, temp=temp)}")
    if extra_info:
        for line in extra_info:
            print(line)
    print("Trạng thái: Đang chờ thông báo đăng ký môn... (Nhấn Ctrl+C để thoát)")
    print("=" * 64)

    def _callback(ch: Any, method: Any, _properties: Any, body: bytes) -> None:
        try:
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"[CẢNH BÁO] Bỏ qua message không đúng định dạng JSON: {exc}")
            ch.basic_ack(delivery_tag=method.delivery_tag)
            return

        try:
            on_message(payload)
        finally:
            ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(
        queue=actual_queue,
        on_message_callback=_callback,
        auto_ack=False,
    )
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[{service_label}] Đã dừng theo yêu cầu người dùng.")
    finally:
        if connection.is_open:
            connection.close()
