import json
import gzip
import pandas as pd
from datetime import datetime, timezone
from zipfile import ZipFile
from pathlib import Path

class BulkProcessor():
    col_names = ["Company Name", "Form Type", "CIK", "Date Filed", "URL"]
    col_dims = [(0, 62), (62, 79), (79, 91), (91, 103), (103, 180)]
    forms_that_update_companyfacts = ["10-K", "10-Q", "8-K", "20-F", "40-F", "6-K"]
    col_dtypes = {0: str, 1: str, 2: str, 3:str}

    # TODO: Figure out an optimal batch size
    def __init__(self, files_per_batch: int = 250):
        self.files_per_batch = files_per_batch

    def determine_delta(self, output_dir: str, daily_index_name: str) -> list[str]:
        """Determines which CIKs published new company facts today.
        Args:
            output_dir str:
            daily_index_name str:
        Returns:
            ciks_to_check list[str]: 
        """
        out_path = Path(output_dir)

        with open(out_path / daily_index_name, "r") as f:
            df = pd.read_fwf(
                f,
                colspecs=self.col_dims,
                names=self.col_names,
                dtype=self.col_dtypes,
                skiprows=10 # First 10 lines are a header
            ) 

        ciks_to_check = df[ df["Form Type"].isin(self.forms_that_update_companyfacts) ]["CIK"].drop_duplicates().tolist()
        for item in ciks_to_check[0:2]:
            print(type(item))
        return ciks_to_check

    def convert_bulk_to_jsonl(self, output_dir: str, zipped_bulk_name: str, ciks: list[str] = []) -> None:
        """Compresses bulk json files into .json.gz file. If no ciks are specified, backfills all companies.

        Args:
            zipped_bulk_path: The path where the zipped bulk can be found.
        
        Returns:
            None
        """
        padded_ciks = self._pad_ciks(ciks)
        target_filenames = {f"{padded_cik}.json" for padded_cik in padded_ciks}

        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        
        with ZipFile(out_path / zipped_bulk_name, "r") as zf:
            matched_files = []

            if len(padded_ciks) > 0:
                matched_files = [ info for info in zf.infolist() if not info.is_dir() and Path(info.filename).name in target_filenames ]
    
                print(
                    f"Matched {len(matched_files)} of {len(target_filenames)} target CIKs."
                )
            else:
                matched_files = [ info for info in zf.infolist() ]

                print(
                    f"Empty cik list. Matched {len(matched_files)}"
                )

            batch_num = 1
            gz_file = None

            try:
                for idx, matched_file in enumerate(matched_files):
                    if idx % self.files_per_batch == 0:
                        if gz_file: # Needed so previous batch files are closed before starting a new batch file.
                            gz_file.close()
                        batch_filename = out_path / f"batch_{batch_num:04d}.jsonl.gz"
                        gz_file = gzip.open(batch_filename, "wt", encoding="utf-8")
                        batch_num += 1

                    with zf.open(matched_file) as f:
                        data = json.load(f)

                        data["_metadata"] = {
                            "source_system" : "edgar_sec_companyfacts",
                            "extracted_at" : datetime.now(timezone.utc).isoformat(),
                            "source_uri" : Path(matched_file.filename).name
                        }

                        gz_file.write(json.dumps(data, separators=(",", ":")) + "\n")
            finally:
                if gz_file:
                    gz_file.close()

    def _pad_ciks(self, ciks: list[str]) -> list[str]:
        """Pads specified ciks to match "CIK{cik:0>10} expected format."

        Args:
            ciks: List of cik(s) to be padded. I.e. ["123456"]

        Returns:
            padded_ciks: List of padded ciks, following "CIK{cik:0>10} format. I.e. CIK0000123456"
        """
        padded_ciks = []

        for cik in ciks:
            padded_ciks.append(f"CIK{cik:0>10}")

        return padded_ciks
                    