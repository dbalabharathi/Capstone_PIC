"""
Wipe all PIC application data so the next pipeline run starts from a clean slate.

Deletes:
  - Firestore collections: products, specifications, reports
  - GCS objects under specs/, reviews/, reports/, pdf/ (keeps the .keep placeholders)

Run: python infra/clear_data.py [--yes]
"""
import os
import sys

from google.cloud import firestore, storage

FIRESTORE_COLLECTIONS = ["products", "specifications", "reports"]
GCS_PREFIXES = ["specs/", "reviews/", "reports/", "pdf/"]


def clear_collection(db: firestore.Client, name: str) -> int:
    count = 0
    docs = db.collection(name).stream()
    batch = db.batch()
    for doc in docs:
        batch.delete(doc.reference)
        count += 1
        if count % 500 == 0:  # Firestore WriteBatch limit
            batch.commit()
            batch = db.batch()
    batch.commit()
    return count


def clear_gcs(client: storage.Client, bucket_name: str) -> int:
    bucket = client.bucket(bucket_name)
    count = 0
    for prefix in GCS_PREFIXES:
        for blob in bucket.list_blobs(prefix=prefix):
            if blob.name.endswith(".keep"):
                continue
            blob.delete()
            count += 1
    return count


def main() -> None:
    project_id = os.environ.get("GCP_PROJECT_ID")
    bucket_name = os.environ.get("GCS_BUCKET", "pic-data")
    if not project_id:
        print("ERROR: GCP_PROJECT_ID environment variable not set.")
        sys.exit(1)

    if "--yes" not in sys.argv:
        reply = input(
            f"This will permanently delete ALL Firestore docs "
            f"({', '.join(FIRESTORE_COLLECTIONS)}) and cached GCS files "
            f"in gs://{bucket_name} for project '{project_id}'. Continue? [y/N] "
        )
        if reply.strip().lower() != "y":
            print("Aborted.")
            return

    db = firestore.Client(project=project_id)
    for name in FIRESTORE_COLLECTIONS:
        n = clear_collection(db, name)
        print(f"  Deleted {n} doc(s) from '{name}'")

    storage_client = storage.Client(project=project_id)
    n = clear_gcs(storage_client, bucket_name)
    print(f"  Deleted {n} object(s) from gs://{bucket_name}")

    print("Done.")


if __name__ == "__main__":
    main()
