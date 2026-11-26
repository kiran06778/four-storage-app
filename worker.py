"""Queue consumer: reads a message, builds a report, saves it to the File share."""
import hashlib
import json
import threading
import time
from datetime import datetime, timezone

import storage


def process_message(msg):
    job = json.loads(msg.content)
    sid = job["id"]

    # Table: look up metadata
    row = storage.table().get_entity(partition_key="submission", row_key=sid)

    # Blob: download the file
    data = storage.blob_container().download_blob(row["blob_name"]).readall()

    # Build report
    report = "\n".join([
        "SUBMISSION REPORT",
        f"ID        : {sid}",
        f"Student   : {row['name']} ({row['usn']})",
        f"File      : {row['filename']}",
        f"Size      : {len(data)} bytes",
        f"SHA-256   : {hashlib.sha256(data).hexdigest()}",
        f"Uploaded  : {row['uploaded_at']}",
        f"Processed : {datetime.now(timezone.utc).isoformat()}",
    ]).encode()

    # File share: write report
    report_name = f"{sid}.txt"
    storage.share().get_file_client(report_name).upload_file(report)

    # Table: mark processed
    row["status"] = "processed"
    row["report_name"] = report_name
    storage.table().update_entity(row, mode="merge")


def run_forever(poll_seconds=3):
    q = storage.queue()
    while True:
        try:
            got = False
            for msg in q.receive_messages(max_messages=5, visibility_timeout=60):
                got = True
                try:
                    process_message(msg)
                    q.delete_message(msg)
                except Exception as e:  # leave message; it reappears after timeout
                    print("worker error:", e, flush=True)
            if not got:
                time.sleep(poll_seconds)
        except Exception as e:
            print("worker loop error:", e, flush=True)
            time.sleep(10)


def start_background():
    t = threading.Thread(target=run_forever, daemon=True)
    t.start()
    return t


if __name__ == "__main__":  # run standalone: python worker.py
    run_forever()
