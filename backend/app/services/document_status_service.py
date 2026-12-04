
import json
from pathlib import Path
from threading import Lock

STATUS_FILE = Path("document_status.json")
_status_lock = Lock()


def _load_statuses():
    if not STATUS_FILE.exists():
        return {}

    try:
        with STATUS_FILE.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return {}


def _save_statuses(statuses):
    temporary_file = STATUS_FILE.with_suffix(".tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(statuses, file, indent=4)

    temporary_file.replace(STATUS_FILE)


def set_document_status(
    document_id: str,
    user_id: str,
    filename: str,
    status: str,
    error: str = ""
):
    with _status_lock:
        statuses = _load_statuses()

        statuses[document_id] = {
            "document_id": document_id,
            "user_id": user_id,
            "filename": filename,
            "status": status,
            "error": error
        }

        _save_statuses(statuses)


def get_document_status(document_id: str, user_id: str):
    with _status_lock:
        statuses = _load_statuses()
        status_info = statuses.get(document_id)

        if not status_info:
            return None

        if status_info.get("user_id") != user_id:
            return None

        return status_info


def get_all_document_statuses(user_id: str):
    with _status_lock:
        statuses = _load_statuses()

        return {
            document_id: status_info
            for document_id, status_info in statuses.items()
            if status_info.get("user_id") == user_id
        }


def delete_document_status(document_id: str, user_id: str):
    with _status_lock:
        statuses = _load_statuses()

        status_info = statuses.get(document_id)

        if not status_info or status_info.get("user_id") != user_id:
            return False

        statuses.pop(document_id, None)

        _save_statuses(statuses)

        return True
