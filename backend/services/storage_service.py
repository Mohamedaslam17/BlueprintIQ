import os

class StorageService:
    def __init__(self):
        self.mode = os.getenv("STORAGE_MODE", "local")
        self.bucket = os.getenv("STORAGE_BUCKET")
        self.region = os.getenv("STORAGE_REGION")
        self.projects_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'projects')

        if self.mode == "s3":
            import boto3
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv("STORAGE_ACCESS_KEY"),
                aws_secret_access_key=os.getenv("STORAGE_SECRET_KEY"),
                region_name=self.region
            )

    def save_file(self, project_id: str, file_name: str, file_content: bytes) -> str:
        if self.mode == "local":
            doc_dir = os.path.join(self.projects_dir, project_id, 'documents')
            os.makedirs(doc_dir, exist_ok=True)
            file_path = os.path.join(doc_dir, file_name)
            with open(file_path, 'wb') as f:
                f.write(file_content)
            return file_path
        elif self.mode == "s3" and self.bucket:
            s3_key = f"projects/{project_id}/documents/{file_name}"
            self.s3_client.put_object(
                Bucket=self.bucket,
                Key=s3_key,
                Body=file_content
            )
            return f"s3://{self.bucket}/{s3_key}"
        else:
            # Fallback if misconfigured
            return "misconfigured_storage"

    def delete_project_files(self, project_id: str):
        if self.mode == "local":
            import shutil
            project_dir = os.path.join(self.projects_dir, project_id)
            if os.path.exists(project_dir):
                try:
                    shutil.rmtree(project_dir)
                except Exception as e:
                    print(f"Failed to delete local project dir {project_dir}: {e}")
        elif self.mode == "s3" and self.bucket:
            response = self.s3_client.list_objects_v2(Bucket=self.bucket, Prefix=f"projects/{project_id}/")
            if 'Contents' in response:
                objects_to_delete = [{'Key': obj['Key']} for obj in response['Contents']]
                self.s3_client.delete_objects(
                    Bucket=self.bucket,
                    Delete={'Objects': objects_to_delete}
                )

storage_service = StorageService()
