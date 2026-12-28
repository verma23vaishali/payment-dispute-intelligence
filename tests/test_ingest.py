import zipfile

import pytest

from disputes.ingest import extract_csvs


def test_zip_paths_cannot_escape_the_folder(tmp_path):
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("../../evil.csv", "x\n1\n")
    raw = tmp_path / "raw"
    raw.mkdir()
    assert extract_csvs(archive, raw) == [raw / "a_0.csv"]


def test_zip_without_csv_fails(tmp_path):
    archive = tmp_path / "a.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("readme.txt", "hi")
    with pytest.raises(ValueError, match="no CSV"):
        extract_csvs(archive, tmp_path)
