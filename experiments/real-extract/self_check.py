"""Content-free skeleton invariant check; never reads source statements."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

WORD = re.compile(r"[^\W_]+", re.UNICODE)


def check(root: Path, manifest: Path | None = None) -> tuple[bool, str]:
    checked = 0
    if manifest is not None:
        rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
        holdout_ids = {r.get("id") for r in rows if r.get("split") in ("holdout", "fresh")}
        skeleton_ids = {p.stem for p in root.rglob("*.json") if p.name != "_vocab.json"}
        if holdout_ids & skeleton_ids:
            return False, "holdout_skeleton"
    for vocab_path in root.rglob("_vocab.json"):
        vocab_data = json.loads(vocab_path.read_text(encoding="utf-8"))
        allowed = set(vocab_data.get("frequencies", {}))
        if any(any(ch.isdigit() for ch in word) for word in allowed):
            return False, "vocabulary_digit"
        for skeleton in vocab_path.parent.glob("*.json"):
            if skeleton.name == "_vocab.json":
                continue
            payload = json.loads(skeleton.read_text(encoding="utf-8"))
            checked += 1
            for page in payload.get("pages", []):
                for item in page.get("words", []):
                    text = item.get("text")
                    if not isinstance(text, str):
                        return False, "non_string_token"
                    if any(ch.isdigit() and ch != "9" for ch in text):
                        return False, "digit_outside_shape"
                    normalized = text.casefold().strip(".,:;()[]{}!?\"'\u201c\u201d\u2018\u2019")
                    if normalized in allowed:
                        continue
                    # Punctuation is retained for geometry cues; every
                    # alphanumeric/combining character in a masked word must
                    # be represented by its A/a/9 shape token.
                    if any((ch.isalnum() or __import__("unicodedata").category(ch)[0] == "M") and ch not in {"A", "a", "9"} for ch in text):
                        return False, "token_not_vocabulary_or_shape"
    return checked > 0, "pass" if checked else "no_skeletons"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    try:
        passed, reason = check(args.root, args.manifest)
    except Exception:
        passed = False
        reason = "check_error"
    print(reason)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
