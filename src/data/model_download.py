"""Download one HuggingFace model into the local cache (piece L.8).

    python -m src.data.model_download org/name

Run by the Local Models Hub in its own process, so Stop can end it at
once; a stopped download carries on from where it was the next time
(``huggingface_hub`` keeps the half-fetched files). Prints ``done`` on
success, ``error: …`` and exits 1 otherwise.

An embedding model (X.7b, ``embedding_models.is_embedding``) is fetched
with only the files the app reads (``embedding_models.patterns_for``);
any other model, the whole repository as before.
"""

from __future__ import annotations

import sys


def main(argv) -> int:
    if len(argv) != 2:
        print("error: give one model id (org/name)")
        return 2
    hf_id = argv[1]
    try:
        from src.data.model_sources import read_address
        kind, hf_id = read_address(hf_id)
        if kind != "hf":
            print("error: not a HuggingFace model")
            return 2
        from huggingface_hub import snapshot_download
        from src.ai.retrieval import embedding_models
        patterns = embedding_models.patterns_for(hf_id)          # X.7b: None for a writing model
        if patterns is None:
            snapshot_download(repo_id=hf_id)
        else:
            snapshot_download(repo_id=hf_id, allow_patterns=patterns)
    except Exception as e:
        print(f"error: {e}", flush=True)
        return 1
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
