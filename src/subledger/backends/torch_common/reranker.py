"""The `pair_reranker` method: a LoRA adapter on a Qwen3-Reranker (SPEC-009 1.6).

The prompt is that of the model page's Transformers method, token for token: a fixed system turn,
the instruction, the query, the document and a fixed assistant turn. The score is the softmax of
the `yes` and `no` logits at the last position. Training is binary cross-entropy on the `yes`
logit minus the `no` logit.

Training runs in `bfloat16`, as `lora` does. Scoring runs in `float32`: in `bfloat16` the score of
a pair moved by up to 0.027 with the batch it was in, so the model page's method did not even agree
with itself within REQ-009-44's 0.001 (measured on an RTX 3080 Ti). A 4-bit model, above 3B
parameters, scores with `bfloat16` compute and has no such guarantee.

The query and the document are data. They are tokenised by a copy of the tokenizer that has no
added tokens, so no token written in them acts as one, and each is cut to `max_length` tokens.
Nothing is padded: rows are grouped by equal token length, as `lora` does.
"""

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from subledger.backends.pairs import PAIR_LABELS
from subledger.backends.torch_common.device import Dtype
from subledger.backends.torch_common.lora import (
    LORA_FILES,
    add_adapter,
    fit_adapter,
    group_by_length,
    load_base,
    needs_four_bit,
    require_bf16,
    save_adapter,
)
from subledger.backends.torch_common.method import (
    Method,
    ModelConfig,
    TrainJob,
    finite_confidence,
    write_config,
)
from subledger.backends.torch_common.ml import Dynamic, load_ml
from subledger.backends.torch_common.weights import Weights
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.registry.models import ModelEntry, ModelKind, Quant

__all__ = ["PAIR_RERANKER", "Fp16PairReranker", "PairPrompt", "StockReranker"]

# The fixed text of the model page: https://huggingface.co/Qwen/Qwen3-Reranker-0.6B
_PREFIX: Final = (
    "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query "
    'and the Instruct provided. Note that the answer can only be "yes" or "no".<|im_end|>\n'
    "<|im_start|>user\n"
)
_SUFFIX: Final = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


class PairPrompt:
    """Turn a pair of texts into token ids."""

    def __init__(self, tokenizer_json: str, instruction: str, max_length: int) -> None:
        """`tokenizer_json` is the serialised tokenizer of the model."""
        tokenizers = load_ml("tokenizers")
        marked = tokenizers.Tokenizer.from_str(tokenizer_json)
        document: dict[str, JsonValue] = json.loads(tokenizer_json)
        document["added_tokens"] = []
        self._plain = tokenizers.Tokenizer.from_str(json.dumps(document))
        self._prefix: list[int] = list(marked.encode(_PREFIX, add_special_tokens=False).ids)
        self._suffix: list[int] = list(marked.encode(_SUFFIX, add_special_tokens=False).ids)
        answers = [marked.token_to_id(label) for label in PAIR_LABELS]
        if None in answers:
            raise SubledgerError(ErrorCode.E_VALIDATION, "The model has no yes and no tokens.")
        self.yes_id, self.no_id = (int(answer) for answer in answers)
        self._instruction = instruction
        self._max_length = max_length  # of the query and of the document, each

    def cut(self, text: str) -> str:
        """The longest start of `text` that is at most `max_length` tokens."""
        found = self._plain.encode(text, add_special_tokens=False)
        while len(found.ids) > self._max_length:
            start_of_excess = found.offsets[self._max_length][0]
            text = text[: min(start_of_excess, len(text) - 1)]
            found = self._plain.encode(text, add_special_tokens=False)
        return text

    def ids(self, query: str, document: str) -> list[int]:
        # One string, as on the model page: tokens can span the joins of its parts.
        body = (
            f"<Instruct>: {self._instruction}\n<Query>: {self.cut(query)}\n"
            f"<Document>: {self.cut(document)}"
        )
        encoded = self._plain.encode(body, add_special_tokens=False)
        return [*self._prefix, *encoded.ids, *self._suffix]

    def rows(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[list[int], int]]:
        """`(token ids, 1)` per row: only the last position is scored."""
        sequences: list[tuple[list[int], int]] = []
        for row in rows:
            query, document = row.get("query"), row.get("document")
            if not isinstance(query, str) or not isinstance(document, str):
                message = "A pair needs a query and a document, both text."
                raise SubledgerError(ErrorCode.E_VALIDATION, message)
            sequences.append((self.ids(query, document), 1))
        return sequences


def _load_prompt(directory: Path, instruction: str, max_length: int) -> PairPrompt:
    transformers = load_ml("transformers")
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        directory, local_files_only=True, trust_remote_code=False
    )
    return PairPrompt(tokenizer.backend_tokenizer.to_str(), instruction, max_length)


def _scoring_dtype(device: str, *, four_bit: bool) -> Dtype:
    return require_bf16(device) if four_bit else "float32"


def _quant(entry: ModelEntry, dtype: Dtype) -> Quant:
    """The larger of what training (`dtype`) and scoring the dev rows load."""
    return "q4" if needs_four_bit(entry.params_total) else "fp32"


def _answer_logits(
    causal: Dynamic, prompt: PairPrompt, ids: Sequence[list[int]], device: str
) -> Dynamic:
    """The `no` and `yes` logits at the last position of sequences of one length: `[n, 2]`, in
    the dtype of the model."""
    torch = load_ml("torch")
    tokens = torch.tensor(list(ids), dtype=torch.long, device=device)
    hidden = causal.get_decoder()(input_ids=tokens, use_cache=False).last_hidden_state
    # The output layer runs on the last position only: the vocabulary is large.
    logits = causal.get_output_embeddings()(hidden[:, -1])
    return torch.stack([logits[:, prompt.no_id], logits[:, prompt.yes_id]], dim=1)


def _probabilities(
    causal: Dynamic,
    prompt: PairPrompt,
    sequences: Sequence[tuple[list[int], int]],
    *,
    batch_size: int,
    device: str,
) -> list[float]:
    """The probability of `yes` for each sequence, in order."""
    torch = load_ml("torch")
    scores = [0.0] * len(sequences)
    for group in group_by_length(sequences):
        for start in range(0, len(group), batch_size):
            part = group[start : start + batch_size]
            with torch.inference_mode():
                answers = _answer_logits(causal, prompt, [sequences[i][0] for i in part], device)
                # The arithmetic of the model page, in the dtype of the logits (REQ-009-44).
                found = answers.log_softmax(dim=1)[:, 1].exp()
            for position, score in zip(part, found.tolist(), strict=True):
                scores[position] = finite_confidence(float(score))
    return scores


class StockReranker:
    """The base model without an adapter."""

    def __init__(
        self,
        weights: Weights,
        instruction: str,
        *,
        device: str,
        max_length: int = 256,
        batch_size: int = 8,
    ) -> None:
        four_bit = needs_four_bit(weights.entry.params_total)
        dtype = _scoring_dtype(device, four_bit=four_bit)
        self._model = load_base(weights.directory, device, dtype, four_bit=four_bit).eval()
        self.prompt = _load_prompt(weights.directory, instruction, max_length)
        self._device = device
        self._batch_size = batch_size

    def scores(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[float]:
        """The probability of `yes` for each `{"query", "document"}` row."""
        return _probabilities(
            self._model,
            self.prompt,
            self.prompt.rows(rows),
            batch_size=self._batch_size,
            device=self._device,
        )


class Fp16PairReranker:
    """Score one dedicated replay pair at a time with the pinned answer tokens."""

    def __init__(self, weights: Weights, instruction: str) -> None:
        self._prompt = _load_prompt(weights.directory, instruction, max_length=256)
        if (self._prompt.yes_id, self._prompt.no_id) != (9693, 2152):
            raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The reranker answer tokens changed.")
        self._model = load_base(weights.directory, "cuda", "float16", four_bit=False).eval()

    def log_yes(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[float]:
        """Return FP32 log-softmax values from the FP16 model's final-token logits."""
        torch = load_ml("torch")
        scores: list[float] = []
        with torch.inference_mode():
            for ids, _ in self._prompt.rows(rows):
                logits = _answer_logits(self._model, self._prompt, [ids], "cuda")
                score = float(logits.float().log_softmax(dim=1)[0, 1].item())
                if not math.isfinite(score):
                    raise SubledgerError(
                        ErrorCode.E_CHECK_FAILED, "The reranker gave a non-finite score."
                    )
                scores.append(score)
        return scores


def _train(job: TrainJob) -> dict[str, int]:
    torch = load_ml("torch")
    torch.manual_seed(job.seed)
    params = job.settings.pair_params()
    entry = job.weights.entry
    four_bit = needs_four_bit(entry.params_total)
    dtype = require_bf16(job.device)
    prompt = _load_prompt(job.weights.directory, params.instruction, params.max_length)
    sequences = prompt.rows([row.inputs for row in job.train])
    targets = [1.0 if row.label == "yes" else 0.0 for row in job.train]

    base = load_base(job.weights.directory, job.device, dtype, four_bit=four_bit)
    model = add_adapter(job, base, four_bit=four_bit)
    causal = model.get_base_model()

    def group_loss(rows: Sequence[int]) -> Dynamic:
        answers = _answer_logits(causal, prompt, [sequences[i][0] for i in rows], job.device)
        answers = answers.float()
        wanted = torch.tensor([targets[i] for i in rows], device=job.device)
        return torch.nn.functional.binary_cross_entropy_with_logits(
            answers[:, 1] - answers[:, 0], wanted, reduction="sum"
        )

    fit_adapter(job, model, sequences, group_loss)
    save_adapter(job, model)
    write_config(
        job.out_dir,
        ModelConfig(
            base_model=entry.id,
            revision=str(entry.revision),
            text_fields=job.settings.text_fields,
            classes=job.settings.labels,
            max_length=params.max_length,
            batch_size=params.batch_size,
            four_bit=four_bit,
            dtype=_scoring_dtype(job.device, four_bit=four_bit),
            instruction=params.instruction,
        ),
    )
    job.log(f"trained pairs={len(sequences)} four_bit={int(four_bit)} dtype={dtype}")
    return {"torch": job.seed, "shuffle": job.seed}


class _PairClassifier:
    def __init__(
        self, artifact_dir: Path, config: ModelConfig, weights: Weights, device: str
    ) -> None:
        peft = load_ml("peft")
        require_bf16(device)  # an adapter from another machine
        if config.instruction is None:
            raise SubledgerError(ErrorCode.E_VALIDATION, "The artifact holds no instruction.")
        base = load_base(weights.directory, device, config.dtype, four_bit=config.four_bit)
        model = peft.PeftModel.from_pretrained(base, artifact_dir, local_files_only=True)
        self._model = model.eval().get_base_model()
        self._config = config
        self._prompt = _load_prompt(weights.directory, config.instruction, config.max_length)
        self._device = device

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        scores = _probabilities(
            self._model,
            self._prompt,
            self._prompt.rows(rows),
            batch_size=self._config.batch_size,
            device=self._device,
        )
        yes, no = PAIR_LABELS
        return [(yes, score) if score >= 1 - score else (no, 1 - score) for score in scores]


PAIR_RERANKER: Final = Method(
    kind=ModelKind.RERANKER,
    family="qwen3",
    files=LORA_FILES,
    libraries=("peft", "accelerate", "bitsandbytes"),
    quant=_quant,
    train=_train,
    load=_PairClassifier,
)
