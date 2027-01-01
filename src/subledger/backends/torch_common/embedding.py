"""The `embedding_head` method: a classifier on frozen embeddings (REQ-009-33).

The encoder runs on the job's device. The `logreg` head is multinomial logistic regression fitted
on the CPU in float64 from zero weights on the full train set, so the fit uses no randomness. The
`neighbours` head (SPEC-017 section 1.5) fits nothing: it keeps the vectors of the train rows.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from subledger.backends.confidence import RankedPrediction
from subledger.backends.torch_common.device import Dtype
from subledger.backends.torch_common.method import (
    Method,
    ModelConfig,
    TrainJob,
    finite_confidence,
    row_texts,
    write_config,
)
from subledger.backends.torch_common.ml import Dynamic, load_ml
from subledger.backends.torch_common.neighbours import vote
from subledger.backends.torch_common.weights import Weights
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.registry.models import ModelEntry, ModelKind, Quant

__all__ = ["EMBEDDING_HEAD", "HEAD_WEIGHTS_FILE", "Encoder"]

HEAD_WEIGHTS_FILE: Final = "weights.safetensors"
_GRADIENT_TOLERANCE: Final = 1e-9
_VECTORS: Final = "vectors"  # the tensor of the neighbours head


class Encoder:
    """A frozen embedding model: the last token's hidden state, L2-normalised."""

    def __init__(self, directory: Path, device: str, dtype: Dtype = "float32") -> None:
        torch, transformers = load_ml("torch"), load_ml("transformers")
        # Special-token text inside a document stays plain text.
        self._tokenizer = transformers.AutoTokenizer.from_pretrained(
            directory,
            local_files_only=True,
            trust_remote_code=False,
            split_special_tokens=True,
            padding_side="left",
        )
        model = transformers.AutoModel.from_pretrained(
            directory,
            local_files_only=True,
            trust_remote_code=False,
            use_safetensors=True,
            use_kernels=False,  # no GPU kernel code from the Hub
            dtype=getattr(torch, dtype),
        )
        self._model = model.to(device).eval()
        self._device = device
        self._dtype = dtype

    def embed(self, texts: Sequence[str], *, max_length: int, batch_size: int) -> Dynamic:
        """Return one unit vector per text: a float32 numpy array `[len(texts), dimension]`."""
        torch, np = load_ml("torch"), load_ml("numpy")
        parts: list[Dynamic] = []
        for start in range(0, len(texts), batch_size):
            batch = self._tokenizer(
                list(texts[start : start + batch_size]),
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            ).to(self._device)
            with torch.inference_mode():
                hidden = self._model(**batch, use_cache=False).last_hidden_state
            # Left padding puts every row's last token at the end.
            parts.append(torch.nn.functional.normalize(hidden[:, -1].float(), dim=1).cpu())
        if not parts:
            return np.zeros((0, 0), dtype=np.float32)
        vectors = torch.cat(parts).numpy()
        if self._dtype == "float16" and not np.isfinite(vectors).all():
            raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The encoder gave a non-finite vector.")
        return vectors


def _fit_head(
    vectors: Dynamic, targets: Sequence[int], n_classes: int, *, c_milli: int, max_iter: int
) -> tuple[Dynamic, Dynamic]:
    """Minimise summed cross-entropy plus `||coef||^2 / (2 C)`. Return `coef` and `intercept`."""
    torch = load_ml("torch")
    x = torch.from_numpy(vectors).double()
    y = torch.tensor(list(targets), dtype=torch.long)
    coef = torch.zeros((n_classes, x.shape[1]), dtype=torch.float64, requires_grad=True)
    intercept = torch.zeros(n_classes, dtype=torch.float64, requires_grad=True)
    optimiser = torch.optim.LBFGS(
        [coef, intercept],
        max_iter=max_iter,
        tolerance_grad=_GRADIENT_TOLERANCE,
        line_search_fn="strong_wolfe",
    )
    penalty = 1000 / c_milli / 2

    def closure() -> Dynamic:
        optimiser.zero_grad()
        fit = torch.nn.functional.cross_entropy(x @ coef.T + intercept, y, reduction="sum")
        loss = (fit + penalty * (coef * coef).sum()) / len(targets)
        loss.backward()
        return loss

    optimiser.step(closure)
    return coef.detach().float().numpy(), intercept.detach().float().numpy()


def _train(job: TrainJob) -> dict[str, int]:
    torch, safetensors = load_ml("torch"), load_ml("safetensors.numpy")
    torch.manual_seed(job.seed)
    params = job.settings.embedding_params()
    present = {row.label for row in job.train}
    classes = [label for label in job.settings.labels if label in present]
    encoder = Encoder(job.weights.directory, job.device, params.encoder_dtype)
    # Row-ID order: the stored position of a vector is then what breaks a tie between neighbours.
    train = sorted(job.train, key=lambda row: row.row_id)
    texts = row_texts([row.inputs for row in train], job.settings.text_fields)
    vectors = encoder.embed(texts, max_length=params.max_length, batch_size=params.batch_size)
    job.log(f"embedded rows={len(texts)}")
    if params.head == "neighbours":
        tensors = {_VECTORS: vectors.copy(order="C")}
    else:
        targets = [classes.index(row.label) for row in train]
        coef, intercept = _fit_head(
            vectors, targets, len(classes), c_milli=params.c_milli, max_iter=params.max_iter
        )
        job.log(f"fitted classes={len(classes)}")
        tensors = {"coef": coef.copy(order="C"), "intercept": intercept}
    safetensors.save_file(tensors, job.out_dir / HEAD_WEIGHTS_FILE)
    config = ModelConfig(
        base_model=job.weights.entry.id,
        revision=str(job.weights.entry.revision),
        text_fields=job.settings.text_fields,
        classes=classes,
        max_length=params.max_length,
        batch_size=params.batch_size,
        dtype=params.encoder_dtype,
    )
    if params.head == "neighbours":
        config = config.model_copy(
            update={
                "head": "neighbours",
                "neighbours_k": params.neighbours_k,
                "vector_labels": [row.label for row in train],
            }
        )
    write_config(job.out_dir, config)
    return {"torch": job.seed}


class _HeadClassifier:
    def __init__(
        self, artifact_dir: Path, config: ModelConfig, weights: Weights, device: str
    ) -> None:
        tensors = load_ml("safetensors.numpy").load_file(artifact_dir / HEAD_WEIGHTS_FILE)
        self._coef = tensors["coef"]
        self._intercept = tensors["intercept"]
        self._config = config
        self._encoder = Encoder(weights.directory, device, config.dtype)

    def encode_texts(self, texts: Sequence[str]) -> Dynamic:
        return self._encoder.embed(
            texts,
            max_length=self._config.max_length,
            batch_size=self._config.batch_size,
        )

    def _probabilities(self, rows: Sequence[Mapping[str, JsonValue]]) -> Dynamic:
        vectors = self.encode_texts(row_texts(rows, self._config.text_fields))
        return self._vector_probabilities(vectors)

    def _vector_probabilities(self, vectors: Dynamic) -> Dynamic:
        np = load_ml("numpy")
        scores = vectors.astype(np.float64) @ self._coef.astype(np.float64).T
        scores += self._intercept.astype(np.float64)
        exp = np.exp(scores - scores.max(axis=1, keepdims=True))
        return exp / exp.sum(axis=1, keepdims=True)

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        if not rows:
            return []
        return [
            (self._config.classes[int(row.argmax())], finite_confidence(float(row.max())))
            for row in self._probabilities(rows)
        ]

    def classify_ranked(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[RankedPrediction]:
        return self.rank_with_vectors(rows)[0] if rows else []

    def rank_with_vectors(
        self, rows: Sequence[Mapping[str, JsonValue]]
    ) -> tuple[list[RankedPrediction], Dynamic]:
        vectors = self.encode_texts(row_texts(rows, self._config.text_fields))
        if not rows:
            return [], vectors
        np = load_ml("numpy")
        probabilities = self._vector_probabilities(vectors)
        order = np.argsort(-probabilities, axis=1, kind="stable")[:, :5]
        found: list[RankedPrediction] = []
        for row, ranked in zip(probabilities, order, strict=True):
            first = float(row[ranked[0]])
            second = float(row[ranked[1]]) if len(ranked) > 1 else 0.0
            found.append(
                RankedPrediction(
                    labels=tuple(self._config.classes[int(index)] for index in ranked),
                    confidence=finite_confidence(first),
                    gap=finite_confidence(first - second),
                    scores=tuple(finite_confidence(float(row[index])) for index in ranked),
                )
            )
        return found, vectors


class _NeighboursClassifier:
    def __init__(
        self, artifact_dir: Path, config: ModelConfig, weights: Weights, device: str
    ) -> None:
        tensors = load_ml("safetensors.numpy").load_file(artifact_dir / HEAD_WEIGHTS_FILE)
        vectors, labels, k = tensors.get(_VECTORS), config.vector_labels, config.neighbours_k
        if (
            vectors is None
            or not labels
            or k is None
            or k < 1
            or len(vectors) != len(labels)
            or not set(labels) <= set(config.classes)
        ):
            raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")
        self._vectors = vectors.astype(load_ml("numpy").float64)  # once, not for every query
        self._labels = labels
        self._k = k
        self._config = config
        self._encoder = Encoder(weights.directory, device, config.dtype)

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        if not rows:
            return []
        queries = self._encoder.embed(
            row_texts(rows, self._config.text_fields),
            max_length=self._config.max_length,
            batch_size=self._config.batch_size,
        )
        positions = range(len(self._labels))
        return [vote(self._vectors, self._labels, positions, query, self._k) for query in queries]


def _load(
    artifact_dir: Path, config: ModelConfig, weights: Weights, device: str
) -> _HeadClassifier | _NeighboursClassifier:
    head = _NeighboursClassifier if config.head == "neighbours" else _HeadClassifier
    return head(artifact_dir, config, weights, device)


def _quant(entry: ModelEntry, dtype: Dtype) -> Quant:
    return "fp16" if dtype == "float16" else "fp32"


EMBEDDING_HEAD: Final = Method(
    kind=ModelKind.EMBEDDING,
    files=(HEAD_WEIGHTS_FILE,),
    libraries=(),
    quant=_quant,
    train=_train,
    load=_load,
)
