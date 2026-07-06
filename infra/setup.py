"""
One-time GCP resource bootstrap.
Run: python infra/setup.py

Creates:
  - GCS bucket  (GCS_BUCKET env var, default: pic-data)
  - Firestore database (native mode, already enabled via GCP console)
  - Firestore composite indexes (printed as gcloud commands to run manually)
"""
import os
import sys

from google.cloud import storage


def create_bucket(project_id: str, bucket_name: str, region: str = "us-central1") -> None:
    client = storage.Client(project=project_id)
    bucket = client.bucket(bucket_name)
    if not bucket.exists():
        bucket.create(location=region)
        print(f"  Created bucket: gs://{bucket_name}")
    else:
        print(f"  Bucket already exists: gs://{bucket_name}")
    # Create folder placeholders
    for prefix in ["specs/", "reviews/", "reports/", "pdf/"]:
        blob = bucket.blob(prefix + ".keep")
        if not blob.exists():
            blob.upload_from_string("")
    print("  GCS folder structure ready.")


def print_index_commands(project_id: str) -> None:
    print("\nRun these gcloud commands to create Firestore composite indexes:")
    indexes = [
        ('products', [('category', 'ASCENDING'), ('brand', 'ASCENDING')]),
        ('reports',  [('product_id', 'ASCENDING'), ('report_type', 'ASCENDING')]),
    ]
    for collection, fields in indexes:
        field_args = " ".join(f"--field-config field-path={f},order={o}" for f, o in fields)
        print(
            f"  gcloud firestore indexes composite create "
            f"--project={project_id} --collection-group={collection} {field_args}"
        )


def main() -> None:
    project_id = os.environ.get("GCP_PROJECT_ID")
    if not project_id:
        print("ERROR: GCP_PROJECT_ID environment variable not set.")
        sys.exit(1)
    bucket_name = os.environ.get("GCS_BUCKET", "pic-data")
    print(f"Setting up GCP resources for project: {project_id}")
    create_bucket(project_id, bucket_name)
    print_index_commands(project_id)
    print("\nSetup complete.")


if __name__ == "__main__":
    main()
