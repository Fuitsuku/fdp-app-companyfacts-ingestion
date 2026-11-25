import requests
import shutil

class CompanyFactsManager():
    bulk_url = 'http://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip' # Updated nightly
    chunk_size = 8 * 1024 * 1024 # TODO: revisit on what a good chunk size is

    def __init__(self, user_agent: str):
        self.header = {"User-Agent" : user_agent}

        self.session = requests.session()
        self.session.headers.update(self.header)

    def download_bulk_companyfacts(self, save_path: str):
        """
            Downloads SEC EDGAR company facts history for all companies.
        """
        accept = {"Accept" : "application/zip"}
        with self.session.get(self.bulk_url, stream=True) as response:
            if response.status_code in (403, 404):
                return # Weekend or federal holiday
            response.raise_for_status()

            with open(save_path, "wb") as out_file:
                shutil.copyfileobj(response.raw, out_file, length=self.chunk_size)