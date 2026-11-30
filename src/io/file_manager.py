import io
from google.cloud import storage

class CloudStorageManager():
    def __init__(self, project_id: str, bucket: str):
        self.bucket_name = bucket

        self.client = storage.Client(project=project_id)
        self.bucket = self.client.bucket(self.bucket_name)

    def write_blob_from_stream(self, file_contents: io.BytesIO, destination_blob_name: str):
        blob = self.bucket.blob(destination_blob_name)
        generation_match_precondition = 0

        blob.upload_from_file(file_contents, content_type="application/gzip", if_generation_match=generation_match_precondition)

        return f"gs://{self.bucket_name}/{destination_blob_name}"
    

    def list_blobs(self, prefix: str):

        return [ blob for blob in self.bucket.list_blobs(prefix=prefix) ]