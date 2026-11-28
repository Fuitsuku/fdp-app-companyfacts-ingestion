import requests
import shutil
from pathlib import Path
from datetime import datetime

class CompanyFactsManager():
    bulk_url = 'http://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip' # Updated nightly
    daily_index_url = 'https://www.sec.gov/Archives/edgar/daily-index/'
    chunk_size = 8 * 1024 * 1024 # TODO: revisit on what a good chunk size is

    def __init__(self, user_agent: str, today: datetime.date):
        self.today = today
        self.quarter = (today.month - 1) // 3 + 1
        self.header = {"User-Agent" : user_agent}

        self.session = requests.session()
        self.session.headers.update(self.header)

    def get_bulk_companyfacts(self, output_dir: str, bulk_name: str) -> bool:
        """Fetches SEC EDGAR company facts history for all companies.
        Args:
            save_path str: Path to where the company fact zip should be saved.
        Returns:
            bool: Fetch status.
        
        """
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        accept = {"Accept" : "application/zip"}
        with self.session.get(self.bulk_url, stream=True) as response:
            if response.status_code in (403, 404):
                print(f"{response.status_code} Status Code: Weekend or Federal Holiday")
                return False # Weekend or federal holiday
            response.raise_for_status()

            with open(out_path / bulk_name, "wb") as out_file:
                shutil.copyfileobj(response.raw, out_file, length=self.chunk_size)

        return True

    def get_daily_index(self, output_dir: str, daily_index_name: str) -> bool:
        """Fetches SEC EDGAR .idx of all forms filed today.
        Args:
            save_path str: Path to where the daily index .idx dump should be saved.
        Returns:
            bool: Fetch status.
        """
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        
        url = self.daily_index_url + self._get_daily_index_extension()
        response = self.session.get(url)

        with self.session.get(url, stream=True) as response:
            if response.status_code in (403, 404):
                print(f"{response.status_code} Status Code: No changes found today")
                return False # No changes found today
            response.raise_for_status()

            with open(out_path / daily_index_name, "wb") as out_file:
                out_file.write(response.content)

        return True
    
    def _get_daily_index_extension(self) -> str:
        """Returns date extension for daily-index endpoint
        """

        return f"{self.today.year}/QTR{self.quarter}/crawler.{self.today.year}{self.today.month}{self.today.day - 1}.idx"