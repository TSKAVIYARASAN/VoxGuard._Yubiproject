"""Add CC BY 4.0 public BANKING77 rows to the VoxGuard training set."""
from __future__ import annotations

import csv
import pandas as pd
from pathlib import Path
from urllib.request import urlretrieve

DATA = Path(__file__).resolve().parents[1] / "data"
OUTPUT = DATA / "public_training_data.csv"
PARQUET_BASE = "https://huggingface.co/datasets/PolyAI/banking77/resolve/main/data"

# Mapping is from the BANKING77 ClassLabel schema. These are legitimate
# customer-service questions and are safely mapped to VoxGuard's SAFE class.
SAFE_LABEL_IDS = {
    10, 11, 12, 19, 24, 32, 54, 60, 64, 67, 73, 74
}
MAX_PER_LABEL = 5


def main() -> None:
    DATA.mkdir(exist_ok=True)
    selected: dict[int, list[str]] = {label: [] for label in SAFE_LABEL_IDS}

    for split in ("train", "test"):
        cache_path = DATA / f".banking77-{split}.parquet"
        url = f"{PARQUET_BASE}/{split}-00000-of-00001.parquet"
        urlretrieve(url, cache_path)
        frame = pd.read_parquet(cache_path)
        for row in frame.itertuples(index=False):
            label = int(row.label)
            if label in SAFE_LABEL_IDS and len(selected[label]) < MAX_PER_LABEL:
                text = " ".join(str(row.text).split()).strip()
                if text:
                    selected[label].append(text)

    public_rows: list[str] = []
    seen: set[str] = set()
    for label in sorted(selected):
        for text in selected[label]:
            normalised = text.lower()
            if normalised not in seen:
                seen.add(normalised)
                public_rows.append(text)

    with open(OUTPUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["text", "label"])
        writer.writerows((text, "SAFE") for text in public_rows)

    print(f"wrote {len(public_rows)} public SAFE rows to {OUTPUT}")


if __name__ == "__main__":
    main()
