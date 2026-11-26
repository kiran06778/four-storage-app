"""All four Azure Storage clients in one place."""
import os

from azure.data.tables import TableServiceClient
from azure.storage.blob import BlobServiceClient
from azure.storage.fileshare import ShareServiceClient
from azure.storage.queue import QueueClient

CONN = os.environ.get("AZURE_STORAGE_CONNECTION_STRING", "")

BLOB_CONTAINER = "submissions"
TABLE_NAME = "submissions"
QUEUE_NAME = "process-queue"
FILE_SHARE = "reports"


def blob_container():
    """Blob: raw uploaded files."""
    return BlobServiceClient.from_connection_string(CONN).get_container_client(BLOB_CONTAINER)


def table():
    """Table: submission metadata (NoSQL key/value rows)."""
    return TableServiceClient.from_connection_string(CONN).get_table_client(TABLE_NAME)


def queue():
    """Queue: work items for the background worker."""
    return QueueClient.from_connection_string(CONN, QUEUE_NAME)


def share():
    """File share: generated reports, shareable like a network drive."""
    return ShareServiceClient.from_connection_string(CONN).get_share_client(FILE_SHARE)
