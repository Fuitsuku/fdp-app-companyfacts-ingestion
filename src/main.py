import os
from dotenv import load_dotenv
from datetime import datetime
from src.io.request_manager import CompanyFactsManager
from src.logic.bulk_processor import BulkProcessor
from src.io.file_manager import CloudStorageManager

def load_environment_variables() -> dict:
    load_dotenv()

    required_variables = ["USER_AGENT", "DAILY_INDEX_NAME", "OUTPUT_DIR", "BUCKET_NAME", "PROJECT_ID"]

    for variable in required_variables:
        if not os.getenv(variable):
            raise ValueError(f"Missing required environment variable: {variable}")

    return {
        "user_agent"       : os.getenv("USER_AGENT"),
        "bulk_name"        : os.getenv("ZIPPED_BULK_NAME"),
        "daily_index_name" : os.getenv("DAILY_INDEX_NAME"),
        "output_dir"       : os.getenv("OUTPUT_DIR"),
        "bucket_name"      : os.getenv("BUCKET_NAME"),
        "project_id"       : os.getenv("PROJECT_ID")
    }

def main():
    env_vars = load_environment_variables()
    today = datetime.today()
    request_manager = CompanyFactsManager(user_agent=env_vars["user_agent"], today=today)
    bulk_processor = BulkProcessor()
    file_manager = CloudStorageManager(project_id=env_vars["project_id"], bucket=env_vars["bucket_name"])

    companyfacts_entries = file_manager.list_blobs(prefix="metric_type=companyfacts/")
    if len(companyfacts_entries) == 0:
        print("Backfill mode: Loading all CIKs.")
        
        ciks = ["320193"]
    else:
        print("Incremental mode: Pulling daily index to determine CIK delta.")

        success = request_manager.get_daily_index(output_dir=env_vars["output_dir"], daily_index_name=env_vars["daily_index_name"])
        if not success:
            print("Fetching daily index failed.")
            exit(1)

        ciks = bulk_processor.determine_delta(
            output_dir=env_vars["output_dir"],
            daily_index_name=env_vars["daily_index_name"]
        )

        if len(ciks) == 0:
            print("Incremental mode: CIK delta empty. No new companyfacts.")
            exit(0)
        else:
            print(f"Found {len(ciks)} ciks... starting incremental load.")
    
    bulk_stream = request_manager.get_bulk_companyfacts()
    jsonl_stream = bulk_processor.convert_bulk_to_jsonl(
        stream=bulk_stream,
        ciks=ciks
    )

    for file_name, gz_buffer in jsonl_stream:
        destination_blob_name=f"metric_type=companyfacts/date={today.isoformat()[:10]}/{file_name}"

        gcs_uri = file_manager.write_blob_from_stream(destination_blob_name=destination_blob_name, file_contents=gz_buffer)
        gz_buffer.close()
        print(f"Uploaded {gcs_uri}")

    exit(0)

if __name__ == "__main__":
    main()