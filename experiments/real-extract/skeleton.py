"""Create content-free geometric skeletons from work-split PDFs, locally only."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

DATE_START = re.compile(r"^(?:\d{1,4}[-/.]\d{1,2}(?:[-/.]\d{1,4})?|\d{1,2}\s+[A-Za-z\u00C0-\u024F]{3,}\s+\d{2,4}|[A-Za-z\u00C0-\u024F]{3,}\s+\d{1,2},?\s+\d{2,4})$")
TOKEN = re.compile(r"[^\W_]+", re.UNICODE)
MAX_PAGES = 500


def shape(value: str) -> str:
    return "".join("9" if c.isdigit() else "A" if c.isupper() else "a" if c.islower() else "a" if unicodedata.category(c)[0] in {"L", "M"} else c for c in value)


def common_words() -> set[str]:
    from wordfreq import top_n_list

    return {w.casefold() for lang in ("en", "fr") for w in top_n_list(lang, 30000)}


def load_manifest(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


class SafeStop(Exception):
    pass


def read_words(path: Path, file_id: str) -> list[list[dict[str, Any]]]:
    import pdfplumber

    pages: list[list[dict[str, Any]]] = []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_PAGES:
            raise ValueError("page-limit")
        for page_number, page in enumerate(pdf.pages, start=1):
            try:
                pages.append(page.extract_words(extra_attrs=["fontname", "size"], keep_blank_chars=False))
            except Exception as exc:
                print(f"fail\t{type(exc).__name__}\t{file_id}\tpage-{page_number}", file=sys.stderr)
                raise SafeStop from None
    return pages


def normalize_token(text: str) -> str:
    return text.casefold().strip(".,:;()[]{}!?\"'\u201c\u201d\u2018\u2019")


def transaction_rows(pages: list[list[dict[str, Any]]]) -> set[tuple[int, int]]:
    marked: set[tuple[int, int]] = set()
    for page_no, words in enumerate(pages):
        rows: dict[int, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
        for idx, word in enumerate(words):
            # PDF text coordinates use points; grouping to a 2pt baseline bucket.
            rows[round(float(word.get("top", 0)) / 2)].append((idx, word))
        for bucket in rows.values():
            ordered = sorted(bucket, key=lambda item: float(item[1].get("x0", 0)))
            if ordered and DATE_START.match(str(ordered[0][1].get("text", ""))):
                marked.update((page_no, idx) for idx, _ in ordered)
    return marked


def account_tokens(documents: list[tuple[str, list[list[dict[str, Any]]]]]) -> set[str]:
    """Mask repeated upper-page tokens conservatively as possible identity text."""
    if not documents:
        return set()
    counts: Counter[str] = Counter()
    for _, pages in documents:
        found: set[str] = set()
        if pages:
            for word in pages[0]:
                top = float(word.get("top", 0))
                # Only the upper third, where address blocks normally occur.
                if top <= 260:
                    for token in TOKEN.findall(str(word.get("text", ""))):
                        if len(token) > 1:
                            found.add(token.casefold())
        counts.update(found)
    threshold = len(documents)
    return {word for word, count in counts.items() if count == threshold}


def render_document(pages: list[list[dict[str, Any]]], common: set[str], kept: set[str], private_tokens: set[str]) -> tuple[dict[str, Any], Counter[str], int, int]:
    tx = transaction_rows(pages)
    output_pages = []
    vocab: Counter[str] = Counter()
    total = masked = 0
    for page_no, words in enumerate(pages):
        out_words = []
        for index, word in enumerate(words):
            raw = str(word.get("text", ""))
            tokens = [t.casefold() for t in TOKEN.findall(raw)]
            eligible = (bool(raw) and not any(c.isdigit() for c in raw) and
                        normalize_token(raw) in common and normalize_token(raw) in kept and
                        not any(t in private_tokens for t in tokens) and
                        (page_no, index) not in tx)
            safe_text = raw if eligible else shape(raw)
            if eligible:
                vocab[normalize_token(raw)] += 1
            else:
                masked += 1
            total += 1
            out_words.append({"text": safe_text, "page": page_no + 1,
                              "x0": round(float(word.get("x0", 0)), 3),
                              "x1": round(float(word.get("x1", 0)), 3),
                              "top": round(float(word.get("top", 0)), 3),
                              "bottom": round(float(word.get("bottom", 0)), 3),
                              "font": str(word.get("fontname", "")),
                              "size": round(float(word.get("size", 0)), 3)})
        output_pages.append({"page": page_no + 1, "words": out_words})
    return {"schema": "content-free-layout-skeleton-v1", "pages": output_pages}, vocab, total, masked


def build(manifest_path: Path, raw_root: Path, output: Path) -> tuple[int, dict[str, int], dict[str, tuple[int, int]], int, int]:
    rows = [r for r in load_manifest(manifest_path) if r.get("kind") == "pdf" and r.get("split") == "work"]
    groups: dict[tuple[str, str], list[tuple[dict[str, Any], Path, list[list[dict[str, Any]]]]]] = defaultdict(list)
    # First pass stays in this local process; neither text nor extraction errors are printed.
    for row in rows:
        path = raw_root.parent / row["raw_path"] if "raw_path" in row else raw_root / row["bank"] / row["account"] / f"{row.get('period_start') or 'unknown'}_{row.get('period_end') or 'unknown'}_{row['id']}.pdf"
        try:
            pages = read_words(path, row["id"])
        except SafeStop:
            raise
        except Exception as exc:
            print(f"fail\t{type(exc).__name__}\t{row['id']}\tpage-unknown", file=sys.stderr)
            raise SafeStop from None
        groups[(row["bank"], row["account"])].append((row, path, pages))
    common = common_words()
    count = masked = total = 0
    vocab_sizes: dict[str, int] = {}
    account_stats: dict[str, tuple[int, int]] = {}
    for (bank, account), docs in sorted(groups.items()):
        private_tokens = account_tokens([(r["id"], p) for r, _, p in docs])
        df: Counter[str] = Counter()
        for _, _, pages in docs:
            doc_tokens = {normalize_token(str(w.get("text", ""))) for pg in pages for w in pg
                          if not any(c.isdigit() for c in str(w.get("text", "")))}
            df.update(t for t in doc_tokens if t in common and t not in private_tokens)
        threshold = 0.8 * len(docs)
        kept = {token for token, n in df.items() if n >= threshold}
        aggregate: Counter[str] = Counter()
        account_total = account_masked = 0
        for row, _, pages in docs:
            payload, vocab, n, m = render_document(pages, common, kept, private_tokens)
            dest = output / bank / account / f"{row['id']}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
            aggregate.update(vocab)
            count += 1
            account_total += n
            account_masked += m
        vocab_path = output / bank / account / "_vocab.json"
        vocab_path.write_text(json.dumps({"schema": "kept-vocabulary-v1", "frequencies": dict(sorted(aggregate.items()))},
                                         ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        vocab_sizes[f"{bank}/{account}"] = len(aggregate)
        account_stats[f"{bank}/{account}"] = (account_masked, account_total)
        total += account_total
        masked += account_masked
    return count, vocab_sizes, account_stats, masked, total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--raw-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        count, vocab, account_stats, masked, total = build(args.manifest, args.raw_root, args.output)
        print(f"skeletons\t{count}")
        for account, size in sorted(vocab.items()):
            a_masked, a_total = account_stats[account]
            fraction = a_masked / a_total if a_total else 0
            print(f"account_stats\t{account}\tcount={sum(1 for p in (args.output / account).glob('*.json') if p.name != '_vocab.json')}\tvocabulary={size}\tmasked_fraction={fraction:.6f}")
        print(f"masked_fraction\t{masked / total if total else 0:.6f}")
        return 0
    except SafeStop:
        return 1
    except Exception as exc:
        print(f"fail\t{type(exc).__name__}\tunknown\tpage-unknown", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
