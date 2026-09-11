import os
import re
import hashlib
from typing import Optional, Tuple, Dict, Any

class StorageService:
    """
    Production-grade object storage abstraction for BlueprintIQ.
    Supports AWS S3, Cloudflare R2, Supabase Storage, MinIO, and local filesystem fallback.
    Enforces project-isolated, path-traversal safe storage keys:
    projects/{project_id}/{artifact_type}/v{version_number}/{safe_filename}
    """

    def __init__(self):
        self.mode = os.getenv("STORAGE_MODE", "local").lower()
        self.bucket = os.getenv("STORAGE_BUCKET") or os.getenv("AWS_STORAGE_BUCKET_NAME") or os.getenv("S3_BUCKET", "blueprintiq-artifacts")
        self.region = os.getenv("STORAGE_REGION") or os.getenv("AWS_REGION", "us-east-1")
        self.endpoint_url = os.getenv("STORAGE_ENDPOINT_URL") or os.getenv("AWS_ENDPOINT_URL")
        self.access_key = os.getenv("STORAGE_ACCESS_KEY") or os.getenv("AWS_ACCESS_KEY_ID")
        self.secret_key = os.getenv("STORAGE_SECRET_KEY") or os.getenv("AWS_SECRET_ACCESS_KEY")
        
        # Local storage directory root
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.local_root = os.getenv("STORAGE_LOCAL_ROOT", os.path.join(base_dir, "storage"))
        os.makedirs(self.local_root, exist_ok=True)

        self.s3_client = None
        if self.mode == "s3" or (self.access_key and self.secret_key):
            try:
                import boto3
                from botocore.client import Config
                
                client_kwargs: Dict[str, Any] = {
                    "aws_access_key_id": self.access_key,
                    "aws_secret_access_key": self.secret_key,
                    "region_name": self.region,
                    "config": Config(signature_version='s3v4')
                }
                if self.endpoint_url:
                    client_kwargs["endpoint_url"] = self.endpoint_url
                    
                self.s3_client = boto3.client('s3', **client_kwargs)
                self.mode = "s3"
            except Exception as e:
                print(f"[StorageService] Warning: S3 initialization failed ({e}). Falling back to local mode.")
                self.mode = "local"

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename to prevent path traversal and special characters."""
        base = os.path.basename(filename.replace("\\", "/"))
        safe = re.sub(r'[^a-zA-Z0-9_.-]', '_', base)
        return safe if safe else "document"

    @staticmethod
    def get_object_key(project_id: str, artifact_type: str, version: int, filename: str) -> str:
        """Generate canonical project-isolated object key."""
        clean_project_id = re.sub(r'[^a-zA-Z0-9_-]', '', project_id)
        clean_artifact_type = re.sub(r'[^a-zA-Z0-9_-]', '', artifact_type.lower())
        safe_filename = StorageService.sanitize_filename(filename)
        return f"projects/{clean_project_id}/{clean_artifact_type}/v{version}/{safe_filename}"

    @staticmethod
    def compute_hash(content: bytes) -> str:
        """Compute SHA-256 cryptographic hash of binary content."""
        return hashlib.sha256(content).hexdigest()

    def _parse_storage_ref(self, storage_ref: str) -> Tuple[Optional[str], str]:
        """Parse storage reference into (bucket, key)."""
        if storage_ref.startswith("s3://"):
            without_scheme = storage_ref[5:]
            parts = without_scheme.split("/", 1)
            bucket = parts[0]
            key = parts[1] if len(parts) > 1 else ""
            return bucket, key
        elif storage_ref.startswith("projects/"):
            return self.bucket, storage_ref
        else:
            return None, storage_ref

    def upload_file(
        self,
        project_id: str,
        artifact_type: str,
        version: int,
        filename: str,
        content: bytes,
        content_type: Optional[str] = None
    ) -> str:
        """
        Uploads artifact binary content to managed storage.
        Returns canonical storage reference string.
        """
        key = self.get_object_key(project_id, artifact_type, version, filename)
        
        if self.mode == "s3" and self.s3_client:
            extra_args = {}
            if content_type:
                extra_args["ContentType"] = content_type
                
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=content,
                **extra_args
            )
            return f"s3://{self.bucket}/{key}"
        else:
            # Local storage mode
            target_path = os.path.join(self.local_root, *key.split("/"))
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            with open(target_path, "wb") as f:
                f.write(content)
            return target_path

    def download_file_bytes(self, storage_ref: str) -> bytes:
        """
        Downloads and returns binary content for a given storage reference.
        """
        bucket, key = self._parse_storage_ref(storage_ref)
        
        if self.mode == "s3" and self.s3_client and bucket:
            response = self.s3_client.get_object(Bucket=bucket, Key=key)
            return response['Body'].read()
        else:
            # Check direct path or relative path inside local root
            if os.path.exists(storage_ref):
                with open(storage_ref, "rb") as f:
                    return f.read()
            
            # Check inside local root with key
            local_target = os.path.join(self.local_root, *key.split("/"))
            if os.path.exists(local_target):
                with open(local_target, "rb") as f:
                    return f.read()
                    
            # Check inside legacy projects directory if exists
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            legacy_path = os.path.join(base_dir, *key.split("/"))
            if os.path.exists(legacy_path):
                with open(legacy_path, "rb") as f:
                    return f.read()

            raise FileNotFoundError(f"Artifact not found in storage: {storage_ref}")

    def get_signed_url(
        self,
        storage_ref: str,
        expires_in: int = 900,
        download_filename: Optional[str] = None
    ) -> str:
        """
        Generates short-lived presigned URL (15 mins default) for authorized download.
        """
        bucket, key = self._parse_storage_ref(storage_ref)
        
        if self.mode == "s3" and self.s3_client and bucket:
            params = {
                'Bucket': bucket,
                'Key': key
            }
            if download_filename:
                safe_name = self.sanitize_filename(download_filename)
                params['ResponseContentDisposition'] = f'attachment; filename="{safe_name}"'
                
            return self.s3_client.generate_presigned_url(
                'get_object',
                Params=params,
                ExpiresIn=expires_in
            )
        else:
            # In local mode, return clean direct reference path
            return storage_ref

    def file_exists(self, storage_ref: str) -> bool:
        """Check if an artifact exists in storage."""
        try:
            bucket, key = self._parse_storage_ref(storage_ref)
            if self.mode == "s3" and self.s3_client and bucket:
                self.s3_client.head_object(Bucket=bucket, Key=key)
                return True
            else:
                if os.path.exists(storage_ref):
                    return True
                local_target = os.path.join(self.local_root, *key.split("/"))
                return os.path.exists(local_target)
        except Exception:
            return False

    def get_file_size(self, storage_ref: str) -> int:
        """Return file size in bytes."""
        bucket, key = self._parse_storage_ref(storage_ref)
        if self.mode == "s3" and self.s3_client and bucket:
            response = self.s3_client.head_object(Bucket=bucket, Key=key)
            return response.get('ContentLength', 0)
        else:
            if os.path.exists(storage_ref):
                return os.path.getsize(storage_ref)
            local_target = os.path.join(self.local_root, *key.split("/"))
            if os.path.exists(local_target):
                return os.path.getsize(local_target)
            return 0

    def delete_file(self, storage_ref: str) -> bool:
        """Delete an individual artifact from storage."""
        try:
            bucket, key = self._parse_storage_ref(storage_ref)
            if self.mode == "s3" and self.s3_client and bucket:
                self.s3_client.delete_object(Bucket=bucket, Key=key)
                return True
            else:
                if os.path.exists(storage_ref):
                    os.remove(storage_ref)
                    return True
                local_target = os.path.join(self.local_root, *key.split("/"))
                if os.path.exists(local_target):
                    os.remove(local_target)
                    return True
                return False
        except Exception as e:
            print(f"[StorageService] Error deleting file {storage_ref}: {e}")
            return False

    def delete_project_files(self, project_id: str) -> bool:
        """Delete all artifacts belonging to a project."""
        clean_project_id = re.sub(r'[^a-zA-Z0-9_-]', '', project_id)
        prefix = f"projects/{clean_project_id}/"
        
        try:
            if self.mode == "s3" and self.s3_client:
                paginator = self.s3_client.get_paginator('list_objects_v2')
                pages = paginator.paginate(Bucket=self.bucket, Prefix=prefix)
                for page in pages:
                    if 'Contents' in page:
                        delete_objs = [{'Key': obj['Key']} for obj in page['Contents']]
                        if delete_objs:
                            self.s3_client.delete_objects(
                                Bucket=self.bucket,
                                Delete={'Objects': delete_objs}
                            )
                return True
            else:
                import shutil
                project_dir = os.path.join(self.local_root, "projects", clean_project_id)
                if os.path.exists(project_dir):
                    shutil.rmtree(project_dir)
                return True
        except Exception as e:
            print(f"[StorageService] Error deleting project storage {project_id}: {e}")
            return False

# Global Singleton Instance
storage_service = StorageService()
