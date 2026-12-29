"""`pair_reranker` on a CUDA card with the real Qwen3-Reranker-0.6B weights.

The weights must be fetched (`subledger model fetch qwen3-reranker-0.6b`;
`SUBLEDGER_MODEL_CACHE` names another cache), else the tests skip. All text is synthetic.
"""

import gc
import importlib
import json
import time
from collections.abc import Callable
from pathlib import Path

import pytest
from test_torch_common import job_spec, require_extra, run_job, use_offline_worker

from subledger.backends import load_predictor, read_dev_predictions
from subledger.backends.local_cuda import LocalCudaBackend
from subledger.backends.pairs import pair_score
from subledger.backends.torch_common.reranker import StockReranker
from subledger.backends.torch_common.weights import ModelSource, Weights
from subledger.core import SubledgerError, canonical_json
from subledger.registry.fetch import default_cache_dir

_MODEL = "qwen3-reranker-0.6b"
_REAL_CACHE = default_cache_dir()  # read at import: the test fixtures move the home directory
_DEFAULT_TASK = "Given a web search query, retrieve relevant passages that answer the query"
_TRANSFER_TASK = "Decide whether the two records are the two sides of the same transfer."
# The first two pairs are the model page's own example. The rest are invented.
_PARITY_PAIRS = (
    ("What is the capital of China?", "The capital of China is Beijing."),
    (
        "Explain gravity",
        "Gravity is a force that attracts two bodies towards each other. It gives weight to "
        "physical objects and is responsible for the movement of planets around the sun.",
    ),
    ("What is the capital of China?", "Gravity is a force that attracts two bodies."),
    ("TRF to savings 500.00 on 3 May", "Transfer from current account 500.00 on 3 May"),
    ("TRF to savings 500.00 on 3 May", "Card payment CAFE ORCHID 12.40 on 19 June"),
    ("Invoice INV-204 Lantern Noodle Bar", "Receipt LANTERN NOODLE ref 204"),
    ("Payment to Quill and Staple", "QUILL&STAPLE CO — £18.00, réf. 7"),
    ("office chairs", "A purchase of furniture for the workplace."),
    ("office chairs", "A monthly software subscription."),
    (" leading and trailing space ", "ends with a full stop.\n\nand a second paragraph"),
    ("", ""),
)


def _require_weights() -> Weights:
    require_extra()
    pytest.importorskip("bitsandbytes")
    if not importlib.import_module("torch").cuda.is_available():
        pytest.skip("no CUDA device")
    source = ModelSource(cache_dir=_REAL_CACHE)
    try:
        return source.verified(source.entry(_MODEL))
    except SubledgerError as err:
        pytest.skip(f"{err.message} {err.hint}")


def _release() -> None:
    gc.collect()
    importlib.import_module("torch").cuda.empty_cache()


def _model_page(directory: Path, task: str) -> tuple[list[list[int]], list[float]]:
    """The model page's "Using Transformers" method, as written there, on `_PARITY_PAIRS`.

    Changed only: the local directory for the hub name, `dtype` and `.cuda()` as in its own
    commented GPU line, and the token ids returned beside the scores. The dtype is `float32`,
    in which the backend scores. In `bfloat16` this method does not agree with itself within
    0.001: its batched and one-pair runs differed by up to 0.027.
    """
    torch = importlib.import_module("torch")
    transformers = importlib.import_module("transformers")

    def format_instruction(instruction: str, query: str, doc: str) -> str:
        return f"<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {doc}"

    tokenizer = transformers.AutoTokenizer.from_pretrained(
        directory, local_files_only=True, padding_side="left"
    )
    model = (
        transformers.AutoModelForCausalLM.from_pretrained(
            directory, local_files_only=True, dtype=torch.float32
        )
        .cuda()
        .eval()
    )
    token_false_id = tokenizer.convert_tokens_to_ids("no")
    token_true_id = tokenizer.convert_tokens_to_ids("yes")
    max_length = 8192
    prefix = (
        "<|im_start|>system\nJudge whether the Document meets the requirements based on the "
        'Query and the Instruct provided. Note that the answer can only be "yes" or "no".'
        "<|im_end|>\n<|im_start|>user\n"
    )
    suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    prefix_tokens = tokenizer.encode(prefix, add_special_tokens=False)
    suffix_tokens = tokenizer.encode(suffix, add_special_tokens=False)

    pairs = [format_instruction(task, query, doc) for query, doc in _PARITY_PAIRS]
    inputs = tokenizer(
        pairs,
        padding=False,
        truncation="longest_first",
        return_attention_mask=False,
        max_length=max_length - len(prefix_tokens) - len(suffix_tokens),
    )
    for i, ele in enumerate(inputs["input_ids"]):
        inputs["input_ids"][i] = prefix_tokens + ele + suffix_tokens
    ids = [list(row) for row in inputs["input_ids"]]
    inputs = tokenizer.pad(inputs, padding=True, return_tensors="pt", max_length=max_length)
    for key in inputs:
        inputs[key] = inputs[key].to(model.device)

    with torch.no_grad():
        batch_scores = model(**inputs).logits[:, -1, :]
        true_vector = batch_scores[:, token_true_id]
        false_vector = batch_scores[:, token_false_id]
        batch_scores = torch.stack([false_vector, true_vector], dim=1)
        batch_scores = torch.nn.functional.log_softmax(batch_scores, dim=1)
        scores = batch_scores[:, 1].exp().tolist()
    return ids, scores


@pytest.mark.gpu
def test_req_009_40_stock_score_parity(record_property: Callable[[str, object], None]) -> None:
    """REQ-009-40: The stock model's score MUST equal the score of the model page's own method on
    fixed pairs, within an absolute difference of 0.001 in the same dtype on the same device."""
    weights = _require_weights()
    rows = [{"query": query, "document": document} for query, document in _PARITY_PAIRS]
    gaps: list[float] = []
    for task in (_DEFAULT_TASK, _TRANSFER_TASK):
        page_ids, page_scores = _model_page(weights.directory, task)
        _release()
        stock = StockReranker(weights, task, device="cuda")
        ids = [sequence for sequence, _ in stock.prompt.rows(rows)]
        scores = stock.scores(rows)
        del stock
        _release()

        assert ids == page_ids  # the prompt, token for token
        gaps += [abs(a - b) for a, b in zip(scores, page_scores, strict=True)]
        if task == _DEFAULT_TASK:
            assert scores[0] > 0.9  # not two broken methods that agree
            assert scores[2] < 0.1
    record_property("max_abs_gap", max(gaps))
    assert max(gaps) <= 0.001


# Invented references. The labels say the opposite of what the text suggests, so the stock model
# cannot be right and only the adapter can fit them.
_REFERENCES = ("AMBER-11", "BASALT-27", "CEDAR-35", "DELTA-48", "EMBER-52", "FJORD-63")
_OVERFIT = [
    *((f"transfer out ref {ref}", f"transfer in ref {ref}", "no") for ref in _REFERENCES),
    *(
        (f"transfer out ref {ref}", f"transfer in ref {other}", "yes")
        for ref, other in zip(_REFERENCES, (*_REFERENCES[1:], _REFERENCES[0]), strict=True)
    ),
]


def _write_pairs(root: Path) -> list[dict[str, str]]:
    """The same pairs as train and dev. Return the dev inputs in row order."""
    pa = importlib.import_module("pyarrow")
    parquet = importlib.import_module("pyarrow.parquet")
    inputs = [{"query": query, "document": document} for query, document, _ in _OVERFIT]
    table = pa.table(
        {
            "row_id": [f"row_{i:02d}" for i in range(len(_OVERFIT))],
            "input_json": [canonical_json(row).decode() for row in inputs],
            "label_json": [canonical_json({"match": label}).decode() for _, _, label in _OVERFIT],
        }
    )
    (root / "inputs").mkdir(parents=True)
    for name in ("train", "dev"):
        parquet.write_table(table, root / "inputs" / f"{name}.parquet")
    return inputs


@pytest.mark.gpu
def test_req_009_41_overfits_and_reloads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, record_property: Callable[[str, object], None]
) -> None:
    """REQ-009-41: `pair_reranker` MUST train an adapter that fits a tiny synthetic pair set, MUST
    write safetensors only, and MUST give the same scores after the artifact is loaded again."""
    weights = _require_weights()
    root = tmp_path / "project"
    inputs = _write_pairs(root)
    labels = [label for _, _, label in _OVERFIT]
    stock = StockReranker(weights, _TRANSFER_TASK, device="cuda")
    stock_right = sum(
        (score >= 0.5) == (label == "yes")
        for score, label in zip(stock.scores(inputs), labels, strict=True)
    )
    del stock
    _release()
    assert stock_right < len(labels) * 3 // 4  # the stock model does not fit these labels
    use_offline_worker(monkeypatch, device="cuda")
    backend = LocalCudaBackend(root, cache_dir=_REAL_CACHE)
    spec = job_spec(root, method="pair_reranker", base_model=_MODEL)
    params: dict[str, str | int] = {
        "text_fields": "query,document",
        "label_field": "match",
        "labels_json": canonical_json(["yes", "no"]).decode(),
        "instruction": _TRANSFER_TASK,
        "max_accepted_error": "0.1",
        "epochs": 12,
        "learning_rate_micro": 500,
    }
    dest = root / "artifacts"

    started = time.perf_counter()
    manifest, log = run_job(
        backend, spec.model_copy(update={"params": params}), dest, timeout_s=900
    )
    seconds = time.perf_counter() - started

    files = {
        "adapter_config.json",
        "adapter_model.safetensors",
        "model.json",
        "dev_predictions.parquet",
        "decision.json",
    }
    assert {entry.path for entry in manifest.files} == files
    for directory in (dest, root / spec.output_dir):
        assert {path.name for path in directory.iterdir()} <= {*files, "manifest.json"}
    assert json.loads((dest / "model.json").read_bytes())["instruction"] == _TRANSFER_TASK
    predictions = read_dev_predictions(dest / "dev_predictions.parquet")
    assert [prediction.label for prediction in predictions] == labels  # it fits every pair

    monkeypatch.setenv("SUBLEDGER_MODEL_CACHE", str(_REAL_CACHE))
    predictor = load_predictor(dest)
    found = predictor.predict(inputs)
    del predictor
    _release()
    saved = [pair_score({"label": p.label, "confidence": p.confidence}) for p in predictions]
    assert [pair_score(output) for output in found] == saved

    peak = next(int(line.split("=")[1]) for line in log if line.startswith("peak_vram_mb="))
    assert 0 < peak <= 12 * 1024
    record_property("peak_vram_mb", peak)
    record_property("job_seconds", round(seconds, 1))
    record_property("stock_right_of_12", stock_right)
