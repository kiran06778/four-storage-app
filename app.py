import json
import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, Response, flash, redirect, render_template, request, url_for  # noqa: E402
from werkzeug.utils import secure_filename  # noqa: E402

import storage  # noqa: E402
import worker  # noqa: E402

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")


def ensure_resources():
    """Create the container/table/queue/share if missing (idempotent)."""
    for fn in (
        lambda: storage.blob_container().create_container(),
        lambda: storage.table().create_table(),
        lambda: storage.queue().create_queue(),
        lambda: storage.share().create_share(),
    ):
        try:
            fn()
        except Exception:
            pass  # already exists


if os.environ.get("AZURE_STORAGE_CONNECTION_STRING"):
    ensure_resources()
    if os.environ.get("RUN_WORKER", "1") == "1":
        worker.start_background()


@app.route("/", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        f = request.files.get("file")
        name = request.form.get("name", "").strip()
        usn = request.form.get("usn", "").strip().upper()
        if not f or not f.filename or not name or not usn:
            flash("Name, USN and a file are required.")
            return redirect(url_for("upload"))

        sid = uuid.uuid4().hex[:12]
        filename = secure_filename(f.filename)
        blob_name = f"{usn}/{sid}-{filename}"
        now = datetime.now(timezone.utc).isoformat()

        # 1. Blob: store the file
        storage.blob_container().upload_blob(blob_name, f.stream)
        # 2. Table: store metadata
        storage.table().create_entity({
            "PartitionKey": "submission", "RowKey": sid,
            "name": name, "usn": usn, "filename": filename,
            "blob_name": blob_name, "uploaded_at": now, "status": "queued",
        })
        # 3. Queue: ask the worker to process it
        storage.queue().send_message(json.dumps({"id": sid}))

        flash(f"Uploaded. Submission ID {sid} is queued.")
        return redirect(url_for("submissions"))
    return render_template("upload.html")


@app.route("/submissions")
def submissions():
    rows = sorted(storage.table().list_entities(),
                  key=lambda r: r["uploaded_at"], reverse=True)
    return render_template("submissions.html", rows=rows)


@app.route("/queue")
def queue_status():
    props = storage.queue().get_queue_properties()
    peek = [m.content for m in storage.queue().peek_messages(max_messages=10)]
    return render_template("queue.html", count=props.approximate_message_count, peek=peek)


@app.route("/reports")
def reports():
    files = [i for i in storage.share().list_directories_and_files() if not i["is_directory"]]
    return render_template("reports.html", files=files)


@app.route("/reports/<name>")
def report(name):
    data = storage.share().get_file_client(secure_filename(name)).download_file().readall()
    return Response(data, mimetype="text/plain")


@app.route("/health")
def health():
    return {"ok": True}


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
