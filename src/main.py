import os
from dotenv import load_dotenv
from src.io.request_manager import CompanyFactsManager
from src.logic.bulk_processor import BulkProcessor

def load_environment_variables() -> dict:
    load_dotenv()

    required_variables = ["USER_AGENT", "ZIPPED_BULK_PATH", "OUTPUT_DIR"]

    for variable in required_variables:
        if not os.getenv(variable):
            raise ValueError(f"Missing required environment variable: {variable}")

    return {
        "user_agent": os.getenv("USER_AGENT"),
        "bulk_path" : os.getenv("ZIPPED_BULK_PATH"),
        "output_dir": os.getenv("OUTPUT_DIR")
    }

def main():
    env_vars = load_environment_variables()

    request_manager = CompanyFactsManager(user_agent=env_vars["user_agent"])
    bulk_processor = BulkProcessor()
    
    # request_manager.download_bulk_companyfacts(save_path=env_vars["bulk_path"])
    test_ciks = ["1777677"]
    bulk_processor.convert_bulk_to_jsonl(
        zipped_bulk_path=env_vars["bulk_path"], 
        output_dir=env_vars["output_dir"], 
        ciks=test_ciks
    )
if __name__ == "__main__":
    main()