"""Download the CFPB complaint archive and unpack its CSV files."""
import shutil
import zipfile
from pathlib import Path

import requests

from . import config


def download(files: list[str], base_url: str, raw_dir: Path) -> list[Path]:
    raw_dir.mkdir(parents=True, exist_ok=True)
    csvs = []
    for name in files:
        archive = raw_dir / name
        if not archive.exists():
            print(f"Downloading {name}")
            partial = archive.with_suffix(".part")
            with requests.get(base_url + name, stream=True, timeout=120) as response:
                response.raise_for_status()
                with open(partial, "wb") as out:
                    out.writelines(response.iter_content(1 << 20))
            partial.rename(archive)  # only a finished download gets the final name
        csvs.extend(extract_csvs(archive, raw_dir))
    return csvs


def extract_csvs(archive: Path, raw_dir: Path) -> list[Path]:
    """Write each CSV under a flat, safe name, ignoring any folders inside the ZIP."""
    paths = []
    with zipfile.ZipFile(archive) as bundle:
        members = [m for m in bundle.namelist() if m.lower().endswith(".csv")
                   and not m.startswith("__MACOSX")]
        if not members:
            raise ValueError(f"{archive.name} contains no CSV file")
        for i, member in enumerate(members):
            target = raw_dir / f"{archive.stem}_{i}.csv"
            with bundle.open(member) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            paths.append(target)
    return paths


def run() -> None:
    source = config.load_config()["source"]
    paths = download(source["files"], source["base_url"], config.RAW)
    (config.DATA / "source.txt").write_text("CFPB")
    print(f"{len(paths)} CSV file(s) ready")
