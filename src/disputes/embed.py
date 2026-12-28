"""Turn text into vectors with WordLlama, a small model that runs on a laptop CPU."""
from functools import lru_cache
from pathlib import Path

import numpy as np


@lru_cache(maxsize=1)
def _model():
    import wordllama

    # The package includes its model files. Pointing the cache at the package itself
    # loads them directly, so nothing is downloaded.
    bundled = Path(wordllama.__file__).parent
    return wordllama.WordLlama.load(cache_dir=bundled, disable_download=True)


def embed(texts) -> np.ndarray:
    """Return one unit-length vector per text, so a dot product is cosine similarity."""
    vectors = np.asarray(_model().embed(list(texts), norm=True), dtype=np.float32)
    return np.nan_to_num(vectors)
