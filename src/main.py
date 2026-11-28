import os
from dotenv import load_dotenv
from datetime import datetime
from src.io.request_manager import CompanyFactsManager
from src.logic.bulk_processor import BulkProcessor
from src.io.file_manager import CloudStorageManager

def load_environment_variables() -> dict:
    load_dotenv()

    required_variables = ["USER_AGENT", "ZIPPED_BULK_NAME", "DAILY_INDEX_NAME", "OUTPUT_DIR", "BUCKET_NAME", "PROJECT_ID"]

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

    data = file_manager.list_blobs(prefix="metric_type=companyfacts/")
    if len(data) == 0:
        ### No history, conducting backfill
        success = request_manager.get_bulk_companyfacts(
            output_dir=env_vars["output_dir"], 
            bulk_name=env_vars["bulk_name"]
        )
        if not success:
            print("Bulk fetch failed.")
            exit(1)

        # Empty ciks array means allow all ciks through.
        bulk_processor.convert_bulk_to_jsonl(
            zipped_bulk_name=env_vars["bulk_name"], 
            output_dir=env_vars["output_dir"], 
            ciks=[]
        )

        for f in os.listdir(env_vars["output_dir"]):
            if f.endswith(".jsonl.gz"):
                file_manager.write_blob(
                    output_dir=env_vars["output_dir"],
                    source_file_name=f,
                    destination_blob_name=f"metric_type=companyfacts/date={today.isoformat()[:10]}/{f}"
                )
        exit(0)

    success = request_manager.get_daily_index(
        output_dir=env_vars["output_dir"],
        daily_index_name=env_vars["daily_index_name"]
    )
    if not success:
        exit(1)

    ciks = bulk_processor.determine_delta(
        output_dir=env_vars["output_dir"],
        daily_index_name=env_vars["daily_index_name"]
    )

    if len(ciks) == 0:
        exit(0) # No changes in companyfacts

    success = request_manager.get_bulk_companyfacts(
        output_dir=env_vars["output_dir"], 
        bulk_name=env_vars["bulk_name"]
    )
    if not success:
        exit(1)

    bulk_processor.convert_bulk_to_jsonl(
        zipped_bulk_name=env_vars["bulk_name"], 
        output_dir=env_vars["output_dir"], 
        ciks=ciks
    )

    for f in os.listdir(env_vars["output_dir"]):
            if f.endswith(".jsonl.gz"):
                file_manager.write_blob(
                    output_dir=env_vars["output_dir"],
                    source_file_name=f,
                    destination_blob_name=f"metric_type=companyfacts/date={today.isoformat()[:10]}/{f}"
                )

    exit(0)

if __name__ == "__main__":
    main()