"""Publisher: Chương trình Đăng ký môn học gửi sự kiện lên RabbitMQ."""

from __future__ import annotations

import argparse
import json
from typing import Any

import pika

from common import (
    DATA_DIR,
    EXCHANGE_NAME,
    connect_rabbitmq,
    load_json_file,
    save_json_file,
    setup_console_utf8,
)

SENT_HISTORY_PATH = DATA_DIR / "sent_messages.json"

SAMPLE_FIVE_COURSES = [
    ("SV001", "KTPM01", 3),
    ("SV001", "CSDL02", 3),
    ("SV001", "MMT03", 3),
    ("SV001", "AI04", 2),
    ("SV001", "WEB05", 4),
]


def load_sent_history() -> list[dict[str, Any]]:
    """Đọc lịch sử thông báo đã gửi."""
    return load_json_file(SENT_HISTORY_PATH, [])


def save_sent_history(history: list[dict[str, Any]]) -> None:
    """Lưu lịch sử thông báo đã gửi."""
    save_json_file(SENT_HISTORY_PATH, history)


def next_message_id(history: list[dict[str, Any]]) -> str:
    """Sinh mã message_id mới theo dạng MSG-001, MSG-002,... không trùng lịch sử."""
    existing = {item.get("message_id") for item in history}
    index = len(history) + 1
    while f"MSG-{index:03d}" in existing:
        index += 1
    return f"MSG-{index:03d}"


def build_message(
    student_id: str,
    course_id: str,
    credits: int,
    message_id: str | None = None,
) -> dict[str, Any]:
    """Tạo payload JSON đúng định dạng bài thực hành."""
    student = student_id.strip()
    course = course_id.strip()
    if not student or not course:
        raise ValueError("Mã sinh viên và mã môn không được để trống.")
    if credits <= 0:
        raise ValueError("Số tín chỉ phải là số nguyên dương.")

    if message_id is None:
        history = load_sent_history()
        msg_id = next_message_id(history)
    else:
        msg_id = message_id.strip()
        if not msg_id:
            raise ValueError("message_id không được để trống.")

    return {
        "message_id": msg_id,
        "student_id": student,
        "course_id": course,
        "credits": int(credits),
    }


def publish_event(msg: dict[str, Any], record_history: bool = True) -> None:
    """Kết nối RabbitMQ, gửi message persistent lên fanout exchange và đóng kết nối."""
    connection, channel = connect_rabbitmq()
    try:
        body = json.dumps(msg, ensure_ascii=False).encode("utf-8")
        properties = pika.BasicProperties(
            delivery_mode=pika.DeliveryMode.Persistent,
            content_type="application/json",
            message_id=msg["message_id"],
        )
        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key="",
            body=body,
            properties=properties,
        )
    finally:
        if connection.is_open:
            connection.close()

    if record_history:
        history = load_sent_history()
        if not any(item.get("message_id") == msg["message_id"] for item in history):
            history.append(msg)
            save_sent_history(history)


def print_sent_message(msg: dict[str, Any], prefix: str = "ĐÃ GỬI") -> None:
    """In thông tin thông báo vừa gửi ra console."""
    print(
        f"[ĐĂNG KÝ - {prefix}] message_id={msg['message_id']} | "
        f"SV={msg['student_id']} | Môn={msg['course_id']} | "
        f"Số tín chỉ={msg['credits']}"
    )


def print_history(history: list[dict[str, Any]]) -> None:
    """Hiển thị danh sách thông báo đã gửi."""
    if not history:
        print("Chưa có thông báo nào trong lịch sử.")
        return
    print("\n--- Lịch sử thông báo đã gửi ---")
    for idx, item in enumerate(history, start=1):
        print(
            f"  {idx}. [{item['message_id']}] SV={item['student_id']} | "
            f"Môn={item['course_id']} | {item['credits']} tín chỉ"
        )


def prompt_non_empty(label: str, default: str) -> str:
    """Nhắc người dùng nhập chuỗi, cho phép nhấn Enter để dùng giá trị mặc định."""
    raw = input(f"{label} [{default}]: ").strip()
    return raw or default


def prompt_positive_int(label: str, default: int) -> int:
    """Nhắc người dùng nhập số nguyên dương."""
    while True:
        raw = input(f"{label} [{default}]: ").strip()
        if not raw:
            return default
        try:
            value = int(raw)
            if value > 0:
                return value
        except ValueError:
            pass
        print("Vui lòng nhập một số nguyên dương.")


def send_sample_five() -> None:
    """Gửi nhanh 5 môn học mẫu để kiểm tra Câu 3 (tắt/bật Học phí)."""
    print("\nĐang gửi 5 thông báo đăng ký môn mẫu...")
    for student_id, course_id, credits in SAMPLE_FIVE_COURSES:
        msg = build_message(student_id, course_id, credits)
        publish_event(msg, record_history=True)
        print_sent_message(msg)
    print("Hoàn tất gửi 5 thông báo (tổng 15 tín chỉ).")


def interactive_menu() -> None:
    """Menu tương tác cho chương trình Đăng ký."""
    print("=" * 64)
    print("SERVICE   : Đăng ký môn học (Publisher)")
    print(f"Exchange  : {EXCHANGE_NAME} (fanout, durable=True)")
    print("=" * 64)

    while True:
        print("\nChọn chức năng:")
        print("  [1] Đăng ký 1 môn học mới")
        print("  [2] Gửi lại thông báo cũ (giữ nguyên message_id - test Câu 5)")
        print("  [3] Đăng ký nhanh 5 môn mẫu (test tắt/bật Học phí - Câu 3)")
        print("  [4] Xem lịch sử thông báo đã gửi")
        print("  [0] Thoát")
        choice = input("Nhập lựa chọn: ").strip()

        if choice == "1":
            student_id = prompt_non_empty("Mã sinh viên", "SV001")
            course_id = prompt_non_empty("Mã môn học", "KTPM01")
            credits = prompt_positive_int("Số tín chỉ", 3)
            msg = build_message(student_id, course_id, credits)
            publish_event(msg, record_history=True)
            print_sent_message(msg)

        elif choice == "2":
            history = load_sent_history()
            print_history(history)
            if not history:
                continue
            raw_idx = input(
                f"Chọn số thứ tự thông báo muốn gửi lại (1-{len(history)}) [mới nhất: {len(history)}]: "
            ).strip()
            idx = len(history) if not raw_idx else int(raw_idx) if raw_idx.isdigit() else -1
            if not (1 <= idx <= len(history)):
                print("Lựa chọn không hợp lệ.")
                continue
            old_msg = history[idx - 1]
            publish_event(old_msg, record_history=False)
            print_sent_message(old_msg, prefix="GỬI LẠI")

        elif choice == "3":
            send_sample_five()

        elif choice == "4":
            print_history(load_sent_history())

        elif choice == "0":
            print("Đã thoát chương trình Đăng ký.")
            break
        else:
            print("Lựa chọn không hợp lệ, vui lòng chọn từ 0 đến 4.")


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Publisher Đăng ký môn học - gửi sự kiện lên RabbitMQ"
    )
    parser.add_argument("--student", help="Mã sinh viên (ví dụ: SV001)")
    parser.add_argument("--course", help="Mã môn học (ví dụ: KTPM01)")
    parser.add_argument("--credits", type=int, default=3, help="Số tín chỉ (mặc định: 3)")
    parser.add_argument("--message-id", help="Chỉ định message_id cụ thể")
    parser.add_argument(
        "--resend",
        metavar="MESSAGE_ID",
        help="Gửi lại thông báo cũ theo message_id (hoặc 'last' cho thông báo gần nhất)",
    )
    parser.add_argument(
        "--batch5",
        action="store_true",
        help="Gửi nhanh 5 môn mẫu cho SV001 (dùng cho Câu 3)",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    if args.batch5:
        send_sample_five()
        return

    if args.resend:
        history = load_sent_history()
        if not history:
            print("Chưa có thông báo nào trong lịch sử để gửi lại.")
            raise SystemExit(1)
        if args.resend.lower() == "last":
            target = history[-1]
        else:
            matches = [m for m in history if m.get("message_id") == args.resend]
            if not matches:
                print(f"Không tìm thấy message_id={args.resend} trong lịch sử.")
                raise SystemExit(1)
            target = matches[0]
        publish_event(target, record_history=False)
        print_sent_message(target, prefix="GỬI LẠI")
        return

    if args.student or args.course:
        msg = build_message(
            student_id=args.student or "SV001",
            course_id=args.course or "KTPM01",
            credits=args.credits,
            message_id=args.message_id,
        )
        publish_event(msg, record_history=True)
        print_sent_message(msg)
        return

    interactive_menu()


if __name__ == "__main__":
    main()
