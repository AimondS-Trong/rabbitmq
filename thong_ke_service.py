"""Subscriber 4 (Mở rộng cho Câu 4): Thống kê sĩ số từng môn mà không sửa Publisher."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from common import (
    DATA_DIR,
    load_json_file,
    run_subscriber,
    save_json_file,
    setup_console_utf8,
)

DEFAULT_QUEUE = "q_thong_ke"
DEFAULT_STATE_PATH = DATA_DIR / "thong_ke_state.json"


class StatsProcessor:
    """Đếm số sinh viên duy nhất đã đăng ký theo từng môn học."""

    def __init__(self, state_path: Path = DEFAULT_STATE_PATH) -> None:
        self.state_path = state_path

    def _load_state(self) -> dict[str, Any]:
        return load_json_file(
            self.state_path,
            {"course_students": {}, "processed_ids": []},
        )

    def _save_state(self, state: dict[str, Any]) -> None:
        save_json_file(self.state_path, state)

    def reset_state(self) -> None:
        """Xóa dữ liệu thống kê cũ."""
        if self.state_path.exists():
            self.state_path.unlink()

    def handle(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Cập nhật sĩ số môn học từ sự kiện đăng ký môn."""
        state = self._load_state()
        msg_id = str(msg["message_id"])
        student_id = str(msg["student_id"])
        course_id = str(msg["course_id"])

        processed_ids: list[str] = list(state.get("processed_ids", []))
        course_students: dict[str, list[str]] = state.get("course_students", {})

        if msg_id in processed_ids:
            counts = {c: len(s) for c, s in course_students.items()}
            summary = ", ".join(f"{c}: {n} SV" for c, n in counts.items()) or "Chưa có dữ liệu"
            return {
                "duplicate": True,
                "counts": counts,
                "output": f"[THỐNG KÊ] [BỎ QUA - TRÙNG] message_id={msg_id} | Sĩ số: {summary}",
            }

        students = list(course_students.get(course_id, []))
        if student_id not in students:
            students.append(student_id)
        course_students[course_id] = students
        state["course_students"] = course_students
        processed_ids.append(msg_id)
        state["processed_ids"] = processed_ids
        self._save_state(state)

        counts = {c: len(s) for c, s in course_students.items()}
        summary = ", ".join(f"{c}: {n} SV" for c, n in counts.items())
        output = (
            f"[THỐNG KÊ] Ghi nhận SV {student_id} vào môn {course_id} "
            f"-> Sĩ số hiện tại: {summary} | message_id={msg_id}"
        )
        return {"duplicate": False, "counts": counts, "output": output}


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Subscriber Thống kê sĩ số từng môn (thêm mới cho Câu 4)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Xóa dữ liệu thống kê cũ trước khi chạy",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    processor = StatsProcessor(state_path=DEFAULT_STATE_PATH)
    if args.reset:
        processor.reset_state()

    def handle_message(msg: dict[str, Any]) -> None:
        result = processor.handle(msg)
        print(result["output"])

    run_subscriber(
        service_label="Thống kê sĩ số (Subscriber mới - Câu 4)",
        default_queue=DEFAULT_QUEUE,
        on_message=handle_message,
    )


if __name__ == "__main__":
    main()
