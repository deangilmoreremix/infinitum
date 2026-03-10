"""
INFINITUM - Storage Manager
Handles GCS uploads of generated campaign parts.
"""

import json
import logging
import uuid
from datetime import datetime
from typing import Optional

from google.cloud import storage
from google.api_core.exceptions import GoogleAPIError

import config

log = logging.getLogger("infinitum.storage")


class StorageManager:
    """
    Uploads CampaignResult parts to GCS.
    Structure: gs://<bucket>/campaigns/<campaign_id>/<section>.txt
               gs://<bucket>/campaigns/<campaign_id>/manifest.json
    """

    def __init__(self):
        self.client = storage.Client(project=config.GCP_PROJECT_ID)
        self.bucket_name = config.GCS_BUCKET_NAME
        self._ensure_bucket()
        log.info(f"StorageManager ready — bucket: gs://{self.bucket_name}")

    def _ensure_bucket(self):
        """Create bucket if it does not exist."""
        try:
            self.bucket = self.client.get_bucket(self.bucket_name)
            log.info(f"  ✓ Bucket exists: gs://{self.bucket_name}")
        except Exception:
            log.info(f"  Creating bucket gs://{self.bucket_name} in {config.GCP_LOCATION}...")
            self.bucket = self.client.create_bucket(
                self.bucket_name,
                location=config.GCP_LOCATION,
            )
            log.info(f"  ✓ Bucket created.")

    def _upload_blob(self, gcs_path: str, data: str, content_type: str = "text/plain") -> str:
        """Upload a string to GCS and return the gs:// URI."""
        blob = self.bucket.blob(gcs_path)
        blob.upload_from_string(data, content_type=content_type)
        return f"gs://{self.bucket_name}/{gcs_path}"

    def upload_campaign(self, campaign_result) -> dict:
        """
        Upload all parts of a CampaignResult to GCS.
        Returns a manifest dict with URIs for each section.
        """
        cid = campaign_result.campaign_id
        base = f"{config.GCS_OUTPUT_PREFIX}/{cid}"
        manifest = {
            "campaign_id": cid,
            "brand_brief": campaign_result.brand_brief,
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "model": config.VERTEX_MODEL_ID,
            "sections": {},
        }

        # Upload each section
        for part in campaign_result.parts:
            gcs_path = f"{base}/{part.section.lower()}.txt"
            uri = self._upload_blob(gcs_path, part.content)
            manifest["sections"][part.section] = {
                "uri": uri,
                "chars": len(part.content),
                "part_index": part.part_index,
            }
            log.info(f"  ✓ Uploaded [{part.section}] → {uri}")

        # Upload raw response
        raw_path = f"{base}/raw_response.txt"
        self._upload_blob(raw_path, campaign_result.raw_response)
        manifest["raw_response_uri"] = f"gs://{self.bucket_name}/{raw_path}"

        # Upload manifest
        manifest_path = f"{base}/manifest.json"
        self._upload_blob(manifest_path, json.dumps(manifest, indent=2), "application/json")
        manifest["manifest_uri"] = f"gs://{self.bucket_name}/{manifest_path}"

        log.info(f"  ✓ Manifest → gs://{self.bucket_name}/{manifest_path}")
        return manifest

    def get_campaign_manifest(self, campaign_id: str) -> Optional[dict]:
        """Retrieve a previously stored campaign manifest."""
        path = f"{config.GCS_OUTPUT_PREFIX}/{campaign_id}/manifest.json"
        blob = self.bucket.blob(path)
        if not blob.exists():
            return None
        return json.loads(blob.download_as_text())

    def list_campaigns(self) -> list[dict]:
        """List all campaign manifests in the bucket."""
        prefix = f"{config.GCS_OUTPUT_PREFIX}/"
        blobs = self.client.list_blobs(self.bucket_name, prefix=prefix)
        manifests = []
        for blob in blobs:
            if blob.name.endswith("manifest.json"):
                try:
                    manifests.append(json.loads(blob.download_as_text()))
                except Exception:
                    pass
        return sorted(manifests, key=lambda x: x.get("generated_at", ""), reverse=True)
