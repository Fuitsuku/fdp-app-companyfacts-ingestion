from google.cloud import storage

class CloudStorageManager():
    def __init__(self, project_id: str, bucket: str):
        self.client = storage.Client(project=project_id)
        self.bucket = self.client.bucket(bucket)

    def write_blob(self, output_dir: str, source_file_name: str, destination_blob_name: str):
        blob = self.bucket.blob(destination_blob_name)
        generation_match_precondition = 0

        blob.upload_from_filename(f"{output_dir}{source_file_name}", if_generation_match=generation_match_precondition)

    def list_blobs(self, prefix: str):

        return [ blob for blob in self.bucket.list_blobs(prefix=prefix) ]

    def get_blob(self, output_dir: str, destination_file_name: str, source_blob_name: str):
        blob = self.bucket.blob(source_blob_name)
        blob.download_to_filename(destination_file_name)

    def close(self):
        self.client.close()
