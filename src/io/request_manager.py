import httpx
from typing import Iterator
from pathlib import Path
from datetime import datetime

class CompanyFactsManager():
    bulk_url = 'https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip' # Updated nightly
    daily_index_url = 'https://www.sec.gov/Archives/edgar/daily-index/'
    chunk_size = 8 * 1024 * 1024 # TODO: revisit on what a good chunk size is

    def __init__(self, user_agent: str, today: datetime.date):
        self.today = today
        self.quarter = (today.month - 1) // 3 + 1
        self.header = {"User-Agent" : user_agent}

        self.client = httpx.Client(headers=self.header)

    def get_bulk_companyfacts(self) -> Iterator[bytes]:
        """Fetches SEC EDGAR company facts history for all companies.
        Args:
            None.
        Returns:
            Iterator[bytes]: Stream of zipped json file chunks.
        
        """
        with self.client.stream("GET", self.bulk_url) as response:
            if response.status_code in (403, 404):
                print(f"{response.status_code} Status Code: Weekend or Federal Holiday")
                return # Weekend or federal holiday
            response.raise_for_status()

            for chunk in response.iter_bytes(chunk_size=self.chunk_size):
                yield chunk

    def get_daily_index(self, output_dir: str, daily_index_name: str) -> bool:
        """Fetches SEC EDGAR .idx of all forms filed today.
        Args:
            output_dir str: Dir to where temporary files are stored during pipeline execution.
            daily_index_name str: File name + file extension for where the daily index data is stored.
        Returns:
            bool: Fetch status.
        """
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        
        url = self.daily_index_url + self._get_daily_index_extension()
        response = self.client.get(url)

        with self.client.stream("GET", url=url) as response:
            if response.status_code in (403, 404):
                print(f"{response.status_code} Status Code: No changes found today")
                return True # No changes found today
            response.raise_for_status()

            with open(out_path / daily_index_name, "wb") as out_file:
                out_file.write(response.read())

        return True
    
    def _get_daily_index_extension(self) -> str:
        """Returns date extension for daily-index endpoint
        """
        output = f"{self.today.year}/QTR{self.quarter}/crawler.{self.today.year}{self.today.month:0>2}{self.today.day:0>2}.idx"
        print(f"daily index extension generated: {output}")

        return output