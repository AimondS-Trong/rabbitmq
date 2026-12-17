"""Subscriber 2: Chương trình Học phí cộng tiền theo tín chỉ và chống cộng trùng."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import (
    DATA_DIR,
    DEFAULT_CREDIT_PRICE,
    format_vnd,
    load_json_file,
    run_subscriber,
    save_json_file,
    setup_console_utf8,
)

DEFAULT_QUEUE = "q_hoc_phi"
DEFAULT_STATE_PATH = DATA_DIR / "hoc_phi_state.json"


class TuitionProcessor:
    """Xử lý cộng học phí cho sinh viên, hỗ trợ chống trùng theo message_id (idempotent)."""

    def __init__(
        self,
        price_per_credit: int = DEFAULT_CREDIT_PRICE,
        state_path: Path = DEFAULT_STATE_PATH,
        dedup: bool = True,
    ) -> None:
        self.price_per_credit = price_per_credit
        self.state_path = state_path
        self.dedup = dedup

    def _load_state(self) -> dict[str, Any]:
        return load_json_file(
            self.state_path,
            {"totals": {}, "processed_ids": []},
        )

    def _save_state(self, state: dict[str, Any]) -> None:
        save_json_file(self.state_path, state)

    def reset_state(self) -> None:
        """Xóa trạng thái học phí đã lưu."""
        if self.state_path.exists():
            self.state_path.unlink()

    def handle(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Xử lý 1 thông báo đăng ký môn và trả về kết quả chi tiết."""
        state = self._load_state()
        msg_id = str(msg["message_id"])
        student_id = str(msg["student_id"])
        course_id = str(msg["course_id"])
        credits = int(msg["credits"])

        current_total = int(state["totals"].get(student_id, 0))
        processed_ids: list[str] = list(state.get("processed_ids", []))

        if self.dedup and msg_id in processed_ids:
            output = (
                f"[HỌC PHÍ] [BỎ QUA - TRÙNG] Đã xử lý message_id={msg_id} trước đó "
                f"(SV {student_id}, môn {course_id}) -> Giữ nguyên tổng: {format_vnd(current_total)}"
            )
            return {
                "duplicate": True,
                "added_amount": 0,
                "total": current_total,
                "output": output,
            }

        added_amount = credits * self.price_per_credit
        new_total = current_total + added_amount
        state["totals"][student_id] = new_total
        if msg_id not in processed_ids:
            processed_ids.append(msg_id)
        state["processed_ids"] = processed_ids
        self._save_state(state)

        dedup_tag = "" if self.dedup else " [TẮT CHỐNG TRÙNG]"
        output = (
            f"[HỌC PHÍ]{dedup_tag} SV {student_id} | Môn {course_id} ({credits} TC x "
            f"{format_vnd(self.price_per_credit)}) = +{format_vnd(added_amount)} "
            f"-> Tổng tiền: {format_vnd(new_total)} | message_id={msg_id}"
        )
        return {
            "duplicate": False,
            "added_amount": added_amount,
            "total": new_total,
            "output": output,
        }


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Subscriber Học phí - tính và cộng dồn học phí khi SV đăng ký môn"
    )
    parser.add_argument(
        "--shared-queue",
        action="store_true",
        help="Đọc chung hàng đợi q_chung với các subscriber khác (mô phỏng Câu 2)",
    )
    parser.add_argument(
        "--temp-queue",
        action="store_true",
        help="Dùng hàng đợi tạm exclusive/auto_delete (mô phỏng mất message khi tắt - Câu 3)",
    )
    parser.add_argument(
        "--no-dedup",
        action="store_true",
        help="Tắt kiểm tra trùng message_id (mô phỏng lỗi cộng 2 lần ở Câu 5)",
    )
    parser.add_argument(
        "--price",
        type=int,
        default=DEFAULT_CREDIT_PRICE,
        help=f"Đơn giá mỗi tín chỉ VNĐ (mặc định: {DEFAULT_CREDIT_PRICE})",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Xóa dữ liệu tổng học phí cũ trước khi chạy",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    if args.shared_queue and args.temp_queue:
        print("[LỖI] Không thể dùng đồng thời --shared-queue và --temp-queue.")
        raise SystemExit(1)

    processor = TuitionProcessor(
        price_per_credit=args.price,
        state_path=DEFAULT_STATE_PATH,
        dedup=not args.no_dedup,
    )
    if args.reset:
        processor.reset_state()

    dedup_status = "BẬT (idempotent theo message_id)" if processor.dedup else "TẮT (--no-dedup: có thể cộng trùng)"
    extra_info = [
        f"Đơn giá   : {format_vnd(processor.price_per_credit)} / tín chỉ",
        f"Chống trùng: {dedup_status}",
    ]

    def handle_message(msg: dict[str, Any]) -> None:
        result = processor.handle(msg)
        print(result["output"])

    run_subscriber(
        service_label="Học phí (Subscriber)",
        default_queue=DEFAULT_QUEUE,
        on_message=handle_message,
        shared=args.shared_queue,
        temp=args.temp_queue,
        extra_info=extra_info,
    )


if __name__ == "__main__":
    main()
