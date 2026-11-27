import os
from dotenv import load_dotenv
from datetime import datetime
from src.io.request_manager import CompanyFactsManager
from src.logic.bulk_processor import BulkProcessor
from src.io.file_manager import CloudStorageManager

def load_environment_variables() -> dict:
    load_dotenv()

    required_variables = ["USER_AGENT", "ZIPPED_BULK_NAME", "DAILY_INDEX_NAME", "OUTPUT_DIR"]

    for variable in required_variables:
        if not os.getenv(variable):
            raise ValueError(f"Missing required environment variable: {variable}")

    return {
        "user_agent"       : os.getenv("USER_AGENT"),
        "bulk_name"        : os.getenv("ZIPPED_BULK_NAME"),
        "daily_index_name" : os.getenv("DAILY_INDEX_NAME"),
        "output_dir"       : os.getenv("OUTPUT_DIR")
    }

def main():
    env_vars = load_environment_variables()
    today = datetime.today()
    request_manager = CompanyFactsManager(user_agent=env_vars["user_agent"], today=today)
    bulk_processor = BulkProcessor()
    file_manager = CloudStorageManager()

    # TODO: Check if GCS directory is empty (do backfill)
    data = file_manager.list_blobs()
    if len(data) == 0:
        ### No history, conducting backfill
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
    
if __name__ == "__main__":
    main()