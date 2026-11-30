from google.cloud import storage

class CloudStorageManager():
    def __init__(self, project_id: str, bucket: str):
        self.client = storage.Client(project=project_id)
        self.bucket = self.client.bucket(bucket)

    def write_blob_from_stream(self, file_contents, destination_blob_name: str):
        blob = self.bucket.blob(destination_blob_name)
        generation_match_precondition = 0

        blob.upload_from_filename(f"{file_contents}", if_generation_match=generation_match_precondition)

    def list_blobs(self, prefix: str):

        return [ blob for blob in self.bucket.list_blobs(prefix=prefix) ]