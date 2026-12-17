"""Subscriber 3: Chương trình Thời khóa biểu lưu và in danh sách môn của sinh viên."""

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

DEFAULT_QUEUE = "q_tkb"
DEFAULT_STATE_PATH = DATA_DIR / "tkb_state.json"


class ScheduleProcessor:
    """Quản lý thời khóa biểu sinh viên từ sự kiện đăng ký môn."""

    def __init__(self, state_path: Path = DEFAULT_STATE_PATH) -> None:
        self.state_path = state_path

    def _load_state(self) -> dict[str, Any]:
        return load_json_file(
            self.state_path,
            {"schedules": {}, "processed_ids": []},
        )

    def _save_state(self, state: dict[str, Any]) -> None:
        save_json_file(self.state_path, state)

    def reset_state(self) -> None:
        """Xóa trạng thái thời khóa biểu đã lưu."""
        if self.state_path.exists():
            self.state_path.unlink()

    def handle(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Thêm môn học vào danh sách của sinh viên nếu chưa xử lý message_id."""
        state = self._load_state()
        msg_id = str(msg["message_id"])
        student_id = str(msg["student_id"])
        course_id = str(msg["course_id"])

        processed_ids: list[str] = list(state.get("processed_ids", []))
        courses: list[str] = list(state["schedules"].get(student_id, []))

        if msg_id in processed_ids:
            output = (
                f"[THỜI KHÓA BIỂU] [BỎ QUA - TRÙNG] message_id={msg_id} "
                f"| Danh sách môn SV {student_id}: {courses}"
            )
            return {"duplicate": True, "courses": courses, "output": output}

        if course_id not in courses:
            courses.append(course_id)
        state["schedules"][student_id] = courses
        processed_ids.append(msg_id)
        state["processed_ids"] = processed_ids
        self._save_state(state)

        output = (
            f"[THỜI KHÓA BIỂU] Đã thêm môn {course_id} cho SV {student_id} "
            f"-> Danh sách môn ({len(courses)}): {courses} | message_id={msg_id}"
        )
        return {"duplicate": False, "courses": courses, "output": output}


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Subscriber Thời khóa biểu - thêm môn và in danh sách môn đã đăng ký"
    )
    parser.add_argument(
        "--shared-queue",
        action="store_true",
        help="Đọc chung hàng đợi q_chung với các subscriber khác (mô phỏng Câu 2)",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Xóa dữ liệu thời khóa biểu cũ trước khi chạy",
    )
    return parser.parse_args()


def main() -> None:
    setup_console_utf8()
    args = parse_args()

    processor = ScheduleProcessor(state_path=DEFAULT_STATE_PATH)
    if args.reset:
        processor.reset_state()

    def handle_message(msg: dict[str, Any]) -> None:
        result = processor.handle(msg)
        print(result["output"])

    run_subscriber(
        service_label="Thời khóa biểu (Subscriber)",
        default_queue=DEFAULT_QUEUE,
        on_message=handle_message,
        shared=args.shared_queue,
    )


if __name__ == "__main__":
    main()
