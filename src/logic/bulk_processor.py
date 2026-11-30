import json
import gzip
import io
import pandas as pd
from pathlib import Path
from typing import Iterator, Tuple
from stream_unzip import stream_unzip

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
        return ciks_to_check

    def convert_bulk_to_jsonl(self, stream: Iterator[bytes], ciks: list[str] = []) -> Iterator[Tuple[str, io.BytesIO]]:
        """Takes in stream of zipped json files, transforms into jsonl.gz files, streams out with file name.

        Args:
            stream Iterator[bytes]: httpx.stream response yielded through python generator.
        
        Returns:
            Iterator[str, io.BytesIO]: Yields stream of (file_name, file_contents)
        """
        batch_num = 1
        files_in_batch = 0

        buffer = io.BytesIO()
        gz_file = gzip.GzipFile(fileobj=buffer, mode="wb")
        padded_ciks = self._pad_ciks(ciks)
        target_filenames = {f"{padded_cik}.json" for padded_cik in padded_ciks}
        
        for file_name_bytes, _, unzipped_chunks in stream_unzip(stream):
            file_name = file_name_bytes.decode("utf-8")
            if not file_name.endswith(".json") or (len(target_filenames) != 0 and file_name not in target_filenames): # Skip files that are not relevant to the jsonl
                for _ in unzipped_chunks:
                    pass
                continue

            raw_json = b"".join(unzipped_chunks)
            if not raw_json.strip():
                continue

            parsed = json.loads(raw_json)
            jsonl_line = (json.dumps(parsed, separators=(",", ":")) + "\n").encode("utf-8")

            gz_file.write(jsonl_line)
            files_in_batch += 1

            if files_in_batch == self.files_per_batch:
                gz_file.close()
                buffer.seek(0)
                batch_name = f"batch_{batch_num:04d}.jsonl.gz"
                batch_num += 1
                files_in_batch = 0

                yield batch_name, buffer

                buffer = io.BytesIO()
                gz_file = gzip.GzipFile(fileobj=buffer, mode="wb")

        # Since total # of files % files_per_batch may not always be 0
        if files_in_batch > 0:
            gz_file.close()
            buffer.seek(0)
            batch_name = f"batch_{batch_num:04d}.jsonl.gz"
            yield batch_name, buffer
        else:
            gz_file.close()
            buffer.close()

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
                    