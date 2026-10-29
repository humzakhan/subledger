"""Bounded, resumable, fictional-only RapidOCR stage (no ledger access).

Run in the existing WSL environment. Prefetch is an explicit setup operation;
ordinary OCR refuses missing weights and never downloads them. GPU runs hold
one advisory lock shared by this module's callers on the local machine.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import re
import statistics
import sys
import tempfile
import threading
import time
from importlib.metadata import version
from pathlib import Path
from typing import Any, Iterator

VERSION = 'tickmark-ocr-1'
RAPIDOCR_VERSION = '3.10.0'
ONNX_RUNTIME_VERSION = '1.31.0'
RAPID_MODEL_SHA256 = {
    'ch_PP-OCRv5_det_mobile.onnx': '4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae',
    'latin_PP-OCRv5_rec_mobile.onnx': 'b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a',
    'ch_ppocr_mobile_v2.0_cls_mobile.onnx': 'e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c',
}
RAPID_OPTIONS = {
    'Global.log_level': 'warning', 'Global.max_side_len': 3500,
    'Global.text_score': .5, 'Global.use_det': True, 'Global.use_cls': True,
    'Global.use_rec': True, 'Det.ocr_version': 'PP-OCRv5',
    'Det.model_type': 'mobile', 'Rec.ocr_version': 'PP-OCRv5',
    'Rec.model_type': 'mobile', 'Rec.lang_type': 'latin',
    'Det.limit_side_len': 3000, 'Det.limit_type': 'max',
    'EngineConfig.onnxruntime.intra_op_num_threads': 1,
    'EngineConfig.onnxruntime.inter_op_num_threads': 1,
}
EASYOCR_VERSION = '1.7.2'
PDFPLUMBER_VERSION = '0.11.10'
MODEL_SHA256 = {
    'craft_mlt_25k.pth': '4a5efbfb48b4081100544e75e1e2b57f8de3d84f213004b14b85fd4b3748db17',
    'latin_g2.pth': 'aaa95be1c4a9cb3496879bed7c520886ce1164f89e026f0c54488394e74e8c55',
}
CAPTURE_TIMEOUT_SECONDS = 180
NATIVE_FLAGS = dict(x_tolerance=3, y_tolerance=3, use_text_flow=False,
                    keep_blank_chars=False, split_at_punctuation=False,
                    expand_ligatures=True)
OPTIONS = dict(decoder='greedy', batch_size=16, workers=0, detail=1,
               paragraph=False, canvas_size=3500, mag_ratio=1.0,
               min_size=5, text_threshold=0.6, low_text=0.3, link_threshold=0.4,
               allowlist=None, width_ths=.5, contrast_ths=.1)
PREPROCESSING = dict(deskew='pixel horizontal projection, +/-3 degrees',
                     coarse_step=.25, fine_step=.05, binary_threshold=160,
                     ocr_line_grouping='vertical overlap >= 0.5 of shorter box; median row position',
                     target_dpi=300, contrast='percentile', amount_crop_pass=True,
                     line_grouping='y-overlap')
FAX_PREPROCESSING = {
    'none': {'version': 'fax-pixels-1', 'operation': 'none'},
    'median3': {'version': 'fax-pixels-1', 'operation': 'grayscale median', 'kernel': [3, 3],
                'placement': 'after existing DPI/contrast preparation; before OCR', 'scope': 'fax only'},
}
MAX_BYTES = 80 * 1024 * 1024
MAX_PAGES = 32
MAX_PIXELS_PAGE = 6_400_000
MAX_PIXELS_TOTAL = 96_000_000
MAX_LINES = 4000
MAX_CAPTURES = 20_000


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def object_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     allow_nan=False).encode()).hexdigest()


def synthetic_root(root: Path, *, writable: bool = False) -> Path:
    root = root.resolve()
    base = (Path('/mnt/f/projects/finance-models-data/synthetic') if os.name != 'nt'
            else Path('F:/projects/finance-models-data/synthetic')).resolve()
    if not root.is_relative_to(base) or root == base:
        raise ValueError('requires a child of the fictional synthetic data root')
    release_name = root.relative_to(base).parts[0]
    if writable and (not release_name.startswith('v3.3') or '.before-' in release_name):
        raise ValueError('backup roots are read-only; supply a separate output_root')
    return root


def confined(root: Path, relative: str) -> Path:
    result = (root / relative).resolve()
    if not result.is_relative_to(root):
        raise ValueError('path escapes fictional root')
    return result


def read_json(path: Path, max_bytes: int = 32 * 1024 * 1024) -> Any:
    if path.stat().st_size > max_bytes:
        raise ValueError('JSON byte bound')
    return json.loads(path.read_text(encoding='utf-8'))


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                     prefix='.ocr-', delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


@contextlib.contextmanager
def gpu_lock() -> Iterator[None]:
    """Fail immediately instead of launching a second GPU job."""
    path = Path(tempfile.gettempdir()) / 'tickmark-ocr-gpu.lock'
    with path.open('a+b') as stream:
        if os.name == 'nt':
            import msvcrt
            stream.seek(0)
            stream.write(b'0')
            stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


@contextlib.contextmanager
def capture_deadline(seconds: float = CAPTURE_TIMEOUT_SECONDS,
                     failure_path: Path | None = None) -> Iterator[None]:
    """A real process deadline: terminate native/GPU work, releasing OS locks.

    This stage is deliberately a subprocess of INT. On expiry the entire OCR
    process exits 124; previously committed capture receipts remain resumable.
    A timer thread is not another heavy worker and does not run OCR itself.
    """
    if not 0 < seconds <= 3600:
        raise ValueError('capture deadline bound')
    done = threading.Event()

    def expire() -> None:
        if done.is_set():
            return
        try:
            if failure_path is not None:
                atomic_json(failure_path, dict(status='timed_out', timeout_seconds=seconds))
            os.write(2, b'OCR capture wall-time limit reached; exiting 124; resume committed captures.\n')
        finally:
            os._exit(124)

    timer = threading.Timer(seconds, expire)
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        done.set()
        timer.cancel()


class RapidReader:
    """Adapt pinned RapidOCR output to the existing pixel/line evidence path."""

    amount_crop_pass = False

    def __init__(self, reader: Any, provider: str) -> None:
        self.reader = reader
        self.provider = provider
        self.runtime_providers: dict[str, list[str]] = {}

    def readtext(self, image: Any, **_legacy_options: Any) -> list:
        output = self.reader(image)
        # Models are lazy-loaded. Verify real session providers after the call;
        # available CUDA EP alone does not prove the model used CUDA.
        for name in ('text_det', 'text_cls', 'text_rec'):
            model = getattr(self.reader, name, None)
            if model is not None:
                providers = list(model.session.session.get_providers())
                if self.provider not in providers:
                    raise RuntimeError(f'{name} did not initialize requested {self.provider}')
                self.runtime_providers[name] = providers
        if output.boxes is None:
            return []
        if output.txts is None or output.scores is None:
            raise ValueError('RapidOCR boxes without text/confidence')
        if not len(output.boxes) == len(output.txts) == len(output.scores) or len(output.boxes) > 20_000:
            raise ValueError('RapidOCR result shape/detection bound')
        return [(quad, str(text), float(score))
                for quad, text, score in zip(output.boxes, output.txts, output.scores)]


def make_rapid_reader(model_dir: Path | None = None, *, device: str = 'cpu',
                      prefetch: bool = False) -> tuple[Any, dict]:
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[name] = '1'
    if version('rapidocr') != RAPIDOCR_VERSION:
        raise ValueError(f'requires rapidocr=={RAPIDOCR_VERSION}')
    # Keep the existing integrator command working: its old explicit EasyOCR
    # directory is a recognized compatibility value, never a model fallback.
    default_dir = Path.home() / 'statement-trial/ocr-prefetch/rapidocr5'
    if model_dir is None or model_dir.resolve() == (Path.home() / '.EasyOCR/model').resolve():
        model_dir = default_dir
    model_dir = model_dir.resolve()
    if device not in ('cpu', 'cuda', 'directml'):
        raise ValueError('RapidOCR device must be cpu, cuda or directml')
    if not prefetch and any(not (model_dir / name).is_file() or digest(model_dir / name) != expected
                            for name, expected in RAPID_MODEL_SHA256.items()):
        raise ValueError('missing or changed pinned RapidOCR model; explicit prefetch required')
    import onnxruntime as ort
    from rapidocr import RapidOCR, OCRVersion, ModelType, LangRec
    if ort.__version__ != ONNX_RUNTIME_VERSION:
        raise ValueError(f'requires ONNX Runtime {ONNX_RUNTIME_VERSION}')
    provider = {'cpu': 'CPUExecutionProvider', 'cuda': 'CUDAExecutionProvider',
                'directml': 'DmlExecutionProvider'}[device]
    if provider not in ort.get_available_providers():
        raise RuntimeError(f'{provider} is unavailable; no silent provider fallback')
    cuda_runtime = None
    if device == 'cuda':
        # cuDNN's cu12/cu13 wheels share nvidia/cudnn/lib. Keep Torch's cu12
        # files intact: install cu13 cuDNN into this env's isolated target.
        # CUDA 13 wheels themselves use nvidia/cu13 and do not collide.
        if os.name != 'nt':
            cudnn_dir = Path(sys.prefix) / 'ort-cu13/nvidia/cudnn/lib'
            if not (cudnn_dir / 'libcudnn.so.9').is_file():
                raise RuntimeError('CUDA 13 cuDNN missing: install nvidia-cudnn-cu13 into '
                                   f'{Path(sys.prefix) / "ort-cu13"}; preserve Torch cu12 libraries')
            ort.preload_dlls(cuda=True, cudnn=False, directory='')
            ort.preload_dlls(cuda=False, cudnn=True, directory=str(cudnn_dir))
            cuda_runtime = dict(preload='explicit isolated cu13 cuDNN; NVIDIA site-package CUDA',
                                cudnn_directory=str(cudnn_dir),
                                cudnn_loader_sha256=digest(cudnn_dir / 'libcudnn.so.9'),
                                packages={name: version(name) for name in (
                                    'nvidia-cublas', 'nvidia-cuda-nvrtc', 'nvidia-cuda-runtime',
                                    'nvidia-cufft', 'nvidia-curand', 'nvidia-nvjitlink')})
        else:
            ort.preload_dlls(directory='')
    params = dict(RAPID_OPTIONS)
    params.update({
        'Global.model_root_dir': str(model_dir),
        'Det.model_path': str(model_dir / 'ch_PP-OCRv5_det_mobile.onnx'),
        'Rec.model_path': str(model_dir / 'latin_PP-OCRv5_rec_mobile.onnx'),
        'Cls.model_path': str(model_dir / 'ch_ppocr_mobile_v2.0_cls_mobile.onnx'),
        'EngineConfig.onnxruntime.use_cuda': device == 'cuda',
        'EngineConfig.onnxruntime.use_dml': device == 'directml',
    })
    started = time.perf_counter()
    # RapidOCR's public update API requires Enum objects for these options;
    # keep a separate JSON-safe copy for stable provenance/cache identities.
    runtime_params = dict(params)
    for key in ('Det.ocr_version', 'Rec.ocr_version'):
        runtime_params[key] = OCRVersion(params[key])
    for key in ('Det.model_type', 'Rec.model_type'):
        runtime_params[key] = ModelType(params[key])
    runtime_params['Rec.lang_type'] = LangRec.LATIN
    reader = RapidOCR(params=runtime_params)
    if prefetch:
        from rapidocr.inference_engine.base import FileInfo
        from rapidocr.utils.download_models import download_task
        model_dir.mkdir(parents=True, exist_ok=True)
        for stage in (reader.cfg.Det, reader.cfg.Cls, reader.cfg.Rec):
            download_task(model_dir, FileInfo(stage.engine_type, stage.ocr_version,
                                             stage.task_type, stage.lang_type, stage.model_type))
    models = {name: digest(model_dir / name) for name in RAPID_MODEL_SHA256}
    if models != RAPID_MODEL_SHA256:
        raise ValueError('RapidOCR model hashes differ from production pins')
    preprocessing = dict(PREPROCESSING, amount_crop_pass=False)
    engine = dict(name='rapidocr', version=RAPIDOCR_VERSION, model_family='PP-OCRv5',
                  recognizer='latin-mobile', languages=['en', 'fr'], onnxruntime=ort.__version__,
                  model_sha256=models, options=params, preprocessing=preprocessing,
                  device=device, requested_provider=provider,
                  available_providers=list(ort.get_available_providers()),
                  startup_seconds=time.perf_counter() - started,
                  orientation='inverse declared capture turn; no hidden text used',
                  code_sha256=digest(Path(__file__)))
    if cuda_runtime is not None:
        engine['cuda_runtime'] = cuda_runtime
    return RapidReader(reader, provider), engine


def make_reader(model_dir: Path | None = None, *, gpu: bool = True,
                prefetch: bool = False, backend: str = 'rapidocr',
                device: str | None = None) -> tuple[Any, dict]:
    # gpu is retained for existing callers and applies to the selectable
    # EasyOCR fallback. Production RapidOCR deliberately defaults to CPU;
    # accelerated ONNX execution requires an explicit device selection.
    if backend == 'rapidocr':
        return make_rapid_reader(model_dir, device=device or 'cpu', prefetch=prefetch)
    if backend != 'easyocr':
        raise ValueError('unknown OCR backend')
    if device not in (None, 'cpu', 'cuda'):
        raise ValueError('EasyOCR fallback supports cpu or cuda only')
    return make_easyocr_reader(model_dir, gpu=gpu if device is None else device == 'cuda', prefetch=prefetch)


def make_easyocr_reader(model_dir: Path | None = None, *, gpu: bool = True,
                        prefetch: bool = False) -> tuple[Any, dict]:
    for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[name] = '1'
    if version('easyocr') != EASYOCR_VERSION:
        raise ValueError(f'requires easyocr=={EASYOCR_VERSION}')
    import torch
    import easyocr
    torch.set_num_threads(1)
    if gpu and not torch.cuda.is_available():
        raise RuntimeError('GPU OCR requested but CUDA unavailable; no silent CPU fallback')
    model_dir = (model_dir or Path.home() / '.EasyOCR/model').resolve()
    if not prefetch and any(not (model_dir / name).is_file() or digest(model_dir / name) != expected
                            for name, expected in MODEL_SHA256.items()):
        raise ValueError('missing or changed pinned OCR model; explicit prefetch/setup required')
    started = time.perf_counter()
    reader = easyocr.Reader(['en', 'fr'], gpu=gpu, model_storage_directory=str(model_dir),
                            download_enabled=prefetch, verbose=False, quantize=False)
    models = {name: digest(model_dir / name) for name in ('craft_mlt_25k.pth', 'latin_g2.pth')}
    if models != MODEL_SHA256:
        raise ValueError('OCR model hashes differ from frozen pins')
    engine = dict(name='easyocr', version=EASYOCR_VERSION, torch=version('torch'),
                  torchvision=version('torchvision'), languages=['en', 'fr'],
                  model_sha256=models, options=OPTIONS, device='cuda' if gpu else 'cpu',
                  preprocessing=PREPROCESSING,
                  gpu_name=torch.cuda.get_device_name(0) if gpu else None,
                  startup_seconds=time.perf_counter() - started,
                  orientation='inverse declared capture turn; no hidden text used',
                  code_sha256=digest(Path(__file__)))
    return reader, engine


def group_lines(words: list[dict], page: int, tolerance: float) -> list[dict]:
    groups: list[list[dict]] = []
    for word in sorted(words, key=lambda w: (w['bbox'][1], w['bbox'][0])):
        # Fixed first-word anchor avoids transitive drift through adjacent rows.
        if not groups or abs(word['bbox'][1] - groups[-1][0]['bbox'][1]) > tolerance:
            groups.append([word])
        else:
            groups[-1].append(word)
    if len(groups) > MAX_LINES:
        raise ValueError('line bound')
    result = []
    for index, group in enumerate(groups, 1):
        group.sort(key=lambda w: w['bbox'][0])
        result.append(dict(id=f'p{page}l{index}', text=' '.join(w['text'] for w in group),
                           bbox=[min(w['bbox'][0] for w in group), min(w['bbox'][1] for w in group),
                                 max(w['bbox'][2] for w in group), max(w['bbox'][3] for w in group)],
                           confidence=min(w.get('confidence', 1.0) for w in group), words=group))
    return result


def deskew(image: Any) -> tuple[Any, dict]:
    """Estimate skew from image ink only; preserve pixels outside rotation frame."""
    import cv2
    import numpy as np
    from PIL import Image
    cv2.setNumThreads(1)
    gray = np.asarray(image.convert('L'))
    height, width = gray.shape
    scale = min(1.0, 1000 / max(width, height))
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ink = (small < PREPROCESSING['binary_threshold']).astype('uint8')
    # Remove page/frame edges from the estimate, without changing OCR pixels.
    margin_y, margin_x = max(1, ink.shape[0] // 50), max(1, ink.shape[1] // 50)
    ink[:margin_y] = 0
    ink[-margin_y:] = 0
    ink[:, :margin_x] = 0
    ink[:, -margin_x:] = 0
    center = (ink.shape[1] / 2, ink.shape[0] / 2)

    def score(angle: float) -> float:
        matrix = cv2.getRotationMatrix2D(center, angle, 1)
        rotated = cv2.warpAffine(ink, matrix, (ink.shape[1], ink.shape[0]), flags=cv2.INTER_NEAREST)
        rows = rotated.sum(axis=1, dtype=np.float64)
        return float(np.dot(rows, rows))

    angles = [i * .25 for i in range(-12, 13)]
    angle = max(angles, key=score)
    angle = max((angle + i * .05 for i in range(-4, 5)), key=score)
    angle = round(angle, 3)
    if abs(angle) < .08:
        return image, dict(angle=0.0, method='horizontal-ink-projection', matrix=[[1, 0, 0], [0, 1, 0]])
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1)
    # Expand canvas so deskew never crops evidence at the page corners.
    cosine, sine = abs(matrix[0, 0]), abs(matrix[0, 1])
    out_width, out_height = math.ceil(height * sine + width * cosine), math.ceil(height * cosine + width * sine)
    matrix[0, 2] += out_width / 2 - width / 2
    matrix[1, 2] += out_height / 2 - height / 2
    rgb = np.asarray(image.convert('RGB'))
    result = Image.fromarray(cv2.warpAffine(rgb, matrix, (out_width, out_height),
                                          flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)))
    image.close()
    return result, dict(angle=angle, method='horizontal-ink-projection', matrix=matrix.tolist())


def ocr_lines(words: list[dict], page: int) -> list[dict]:
    """Group OCR boxes by vertical centers, preserving native grouping separately."""
    if not words:
        return []
    if PREPROCESSING['line_grouping'] == 'y-overlap':
        groups: list[list[dict]] = []
        for word in sorted(words, key=lambda w: ((w['bbox'][1] + w['bbox'][3]) / 2, w['bbox'][0])):
            box = word['bbox']
            center = (box[1] + box[3]) / 2
            choices = []
            for index in range(max(0, len(groups) - 4), len(groups)):
                group = groups[index]
                top = statistics.median(w['bbox'][1] for w in group)
                bottom = statistics.median(w['bbox'][3] for w in group)
                overlap = max(0, min(box[3], bottom) - max(box[1], top))
                shorter = max(1, min(box[3] - box[1], bottom - top))
                if overlap / shorter >= .5:
                    choices.append((abs(center - (top + bottom) / 2), index))
            if choices:
                groups[min(choices)[1]].append(word)
            else:
                groups.append([word])
        groups.sort(key=lambda group: statistics.median(w['bbox'][1] for w in group))
        result = []
        for group in groups:
            # Reuse the ordinary evidence serializer after assigning one row.
            ordered = sorted(group, key=lambda w: w['bbox'][0])
            result.append(dict(id=f'p{page}l{len(result) + 1}', text=' '.join(w['text'] for w in ordered),
                               words=ordered, confidence=min(w.get('confidence', 1.0) for w in ordered),
                               bbox=[min(w['bbox'][0] for w in ordered), min(w['bbox'][1] for w in ordered),
                                     max(w['bbox'][2] for w in ordered), max(w['bbox'][3] for w in ordered)]))
        if len(result) > MAX_LINES:
            raise ValueError('OCR line bound')
        return result
    heights = sorted(w['bbox'][3] - w['bbox'][1] for w in words)
    tolerance = max(3.0, min(16.0, heights[len(heights) // 2] * .55))
    # Group center coordinates while retaining actual detector boxes unchanged.
    adjusted = []
    for word in words:
        copy = dict(word)
        copy['original_bbox'] = word['bbox']
        center = (word['bbox'][1] + word['bbox'][3]) / 2
        copy['bbox'] = [word['bbox'][0], center, word['bbox'][2], center]
        adjusted.append(copy)
    lines = group_lines(adjusted, page, tolerance)
    for line in lines:
        for word in line['words']:
            word['bbox'] = word.pop('original_bbox')
        line['bbox'] = [min(w['bbox'][0] for w in line['words']), min(w['bbox'][1] for w in line['words']),
                        max(w['bbox'][2] for w in line['words']), max(w['bbox'][3] for w in line['words'])]
    return lines


def recognize_amount_regions(image: Any, reader: Any, raw: list) -> tuple[list, dict]:
    """Actual unallowlisted OCR of pixel crops; select by engine confidence only.

    Proposals use detector geometry and numeric-shaped OCR text. Neither the
    native reference nor expected values are available to this function.
    """
    import numpy as np
    from PIL import ImageOps
    result, observations = list(raw), {}
    proposals = []
    for index, (quad, text, confidence) in enumerate(raw):
        text = str(text)
        if (len(text) <= 32 and any(c.isdigit() for c in text)
                and any(c in text for c in '.,')
                and sum(c.isdigit() or c in '., $\u20ac\u00a3+\u2212-()' for c in text) / max(1, len(text)) >= .65):
            proposals.append(index)
    for index in proposals[:96]:
        quad, text, confidence = raw[index]
        x0, y0 = min(float(p[0]) for p in quad), min(float(p[1]) for p in quad)
        x1, y1 = max(float(p[0]) for p in quad), max(float(p[1]) for p in quad)
        height = max(1, y1 - y0)
        best_text, best_confidence = str(text), float(confidence)
        candidates = []
        for margin in (.1, .3):
            crop_box = (max(0, math.floor(x0 - height * margin)), max(0, math.floor(y0 - height * margin)),
                        min(image.width, math.ceil(x1 + height * margin)), min(image.height, math.ceil(y1 + height * margin)))
            with image.crop(crop_box).convert('L') as crop:
                padded = ImageOps.expand(crop, border=max(2, round(height * .15)), fill=255)
                try:
                    reread = reader.recognize(np.asarray(padded), decoder='greedy', batch_size=1,
                                              workers=0, allowlist=None, detail=1, paragraph=False,
                                              contrast_ths=OPTIONS['contrast_ths'])
                finally:
                    padded.close()
            if len(reread) == 1:
                _, candidate, score = reread[0]
                score = float(score)
                if math.isfinite(score):
                    candidates.append(dict(text=str(candidate), confidence=score, crop_bbox=list(crop_box)))
                    if candidate and score > best_confidence:
                        best_text, best_confidence = str(candidate), score
        if candidates:
            observations[index] = dict(initial_text=str(text), initial_confidence=float(confidence),
                                       crop_observations=candidates, selection='highest recognizer confidence; no reference access')
            result[index] = (quad, best_text, best_confidence)
    return result, observations


def printed_reference(pdf_path: Path) -> dict:
    """Actual rendered native text, including headers; never read a ledger."""
    synthetic_root(pdf_path.parent)
    if pdf_path.stat().st_size > MAX_BYTES:
        raise ValueError('PDF byte bound')
    if version('pdfplumber') != PDFPLUMBER_VERSION:
        raise ValueError(f'requires pdfplumber=={PDFPLUMBER_VERSION}')
    import pdfplumber
    pages = []
    with pdfplumber.open(pdf_path) as document:
        if not 1 <= len(document.pages) <= MAX_PAGES:
            raise ValueError('PDF page bound')
        for index, page in enumerate(document.pages, 1):
            try:
                raw = page.extract_words(**NATIVE_FLAGS)
                if len(raw) > 100_000:
                    raise ValueError('PDF word bound')
                words = [dict(text=w['text'], bbox=[w['x0'], w['top'], w['x1'], w['bottom']]) for w in raw]
                pages.append(dict(page=index, width=float(page.width), height=float(page.height),
                                  lines=group_lines(words, index, 3.0)))
            finally:
                page.close()
    return dict(schema='tickmark-printed-reference-1', input_sha256=digest(pdf_path),
                engine=dict(name='pdfplumber', version=PDFPLUMBER_VERSION, flags=NATIVE_FLAGS,
                            line_top_tolerance=3, coordinate_units='PDF points; top-left origin'), pages=pages)


def fax_pixels(image: Any, *, capture_type: str | None, profile: str) -> tuple[Any, str]:
    """Apply the opt-in, measured fax transform; return an owned image.

    Non-fax images and profile=none return the original image unchanged. This
    function never sees OCR text, printed references or expected field values.
    """
    if profile not in FAX_PREPROCESSING:
        raise ValueError('unknown fax preprocessing profile')
    if capture_type != 'fax' or profile == 'none':
        return image, 'none'
    import cv2
    import numpy as np
    from PIL import Image
    cv2.setNumThreads(1)
    with image.convert('RGB') as rgb:
        gray = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2GRAY)
    result = Image.fromarray(cv2.medianBlur(gray, 3))
    image.close()
    return result, 'median3'


def ocr_capture(capture_path: Path, *, reader: Any,
                capture_sha256: str | None = None, turn: int = 0,
                timeout_seconds: float = CAPTURE_TIMEOUT_SECONDS,
                capture_type: str | None = None, fax_preprocess: str = 'none') -> dict:
    with capture_deadline(timeout_seconds):
        return _ocr_capture(capture_path, reader=reader, capture_sha256=capture_sha256, turn=turn,
                             capture_type=capture_type, fax_preprocess=fax_preprocess)


def _ocr_capture(capture_path: Path, *, reader: Any,
                 capture_sha256: str | None = None, turn: int = 0,
                 capture_type: str | None = None, fax_preprocess: str = 'none') -> dict:
    """Read actual raster pixels; turn is a declared image transform, not truth."""
    synthetic_root(capture_path.parent)
    if fax_preprocess not in FAX_PREPROCESSING:
        raise ValueError('unknown fax preprocessing profile')
    if fax_preprocess != 'none' and capture_type is None:
        raise ValueError('fax preprocessing requires an explicit capture type')
    actual_hash = digest(capture_path)
    if capture_sha256 is not None and capture_sha256 != actual_hash:
        raise ValueError('capture input hash mismatch')
    if capture_path.stat().st_size > MAX_BYTES or turn not in (0, 90, 180, 270):
        raise ValueError('capture byte/rotation bound')
    import numpy as np
    import pypdfium2 as pdfium
    from PIL import Image
    started = time.perf_counter()
    pages, total_pixels = [], 0

    def recognize(image: Any, index: int, source_dpi: float = 150.0) -> dict:
        nonlocal total_pixels
        if turn:
            rotated = image.rotate(-turn, expand=True)
            image.close()
            image = rotated
        image, skew = deskew(image)
        try:
            import cv2
            factor = min(PREPROCESSING['target_dpi'] / source_dpi,
                         (12_000_000 / (image.width * image.height)) ** .5,
                         ((192_000_000 - total_pixels) / (image.width * image.height)) ** .5)
            if factor <= 0:
                raise ValueError('upscaled pixel budget exhausted')
            if abs(factor - 1) > .01:
                upscaled = image.resize((max(1, int(image.width * factor)), max(1, int(image.height * factor))), Image.Resampling.LANCZOS)
                image.close()
                image = upscaled
            if PREPROCESSING['contrast'] != 'none':
                gray = np.asarray(image.convert('L'))
                if PREPROCESSING['contrast'] == 'percentile':
                    low, high = np.percentile(gray, [.5, 99.5])
                    adjusted = np.clip((gray.astype('float32') - low) * (255 / max(1, high - low)), 0, 255).astype('uint8')
                elif PREPROCESSING['contrast'] == 'clahe':
                    adjusted = cv2.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(gray)
                else:
                    raise ValueError('unknown contrast normalization')
                image.close()
                image = Image.fromarray(adjusted)
            width, height = image.size
            total_pixels += width * height
            if width * height > 12_000_000 or total_pixels > 192_000_000:
                raise ValueError('capture pixel bound')
            image, fax_applied = fax_pixels(image, capture_type=capture_type, profile=fax_preprocess)
            raw = reader.readtext(np.asarray(image.convert('RGB')), **OPTIONS)
            if len(raw) > 20_000:
                raise ValueError('OCR detection bound')
            crop_observations = {}
            if PREPROCESSING['amount_crop_pass'] and getattr(reader, 'amount_crop_pass', True):
                raw, crop_observations = recognize_amount_regions(image, reader, raw)
            words = []
            for raw_index, (quad, text, confidence) in enumerate(raw):
                box = [min(float(p[0]) for p in quad), min(float(p[1]) for p in quad),
                       max(float(p[0]) for p in quad), max(float(p[1]) for p in quad)]
                score = float(confidence)
                if not math.isfinite(score) or not all(math.isfinite(x) for x in box):
                    raise ValueError('nonfinite OCR result')
                word = dict(text=str(text), bbox=box, confidence=score,
                            polygon=[[float(x), float(y)] for x, y in quad])
                if raw_index in crop_observations:
                    word.update(crop_observations[raw_index])
                words.append(word)
            return dict(page=index, width=width, height=height,
                        inverse_capture_turn=turn, deskew=skew, upscale_factor=factor,
                        fax_preprocess_applied=fax_applied,
                        effective_dpi=source_dpi * factor, lines=ocr_lines(words, index))
        finally:
            image.close()

    if capture_path.suffix.lower() == '.pdf':
        with pdfium.PdfDocument(str(capture_path)) as document:
            if not 1 <= len(document) <= MAX_PAGES:
                raise ValueError('capture page bound')
            for index in range(len(document)):
                page = document[index]
                try:
                    width, height = page.get_size()
                    budget = min(MAX_PIXELS_PAGE, MAX_PIXELS_TOTAL // len(document))
                    images = list(page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE], max_depth=2))
                    if len(images) == 1:
                        # Our capture PDFs contain one raster per page. Decode
                        # its original pixels rather than resampling fax text.
                        iw, ih = images[0].get_px_size()
                        if iw * ih > budget:
                            raise ValueError('embedded capture image pixel bound')
                        # Render at the embedded image's actual resolution;
                        # use an owned page bitmap, not a borrowed image bitmap.
                        scale = min(iw / width, ih / height)
                        bitmap = page.render(scale=scale)
                    else:
                        scale = min(150 / 72, ((budget - 10_000) / (width * height)) ** .5)
                        bitmap = page.render(scale=scale)
                    try:
                        image = bitmap.to_pil().copy()
                    finally:
                        bitmap.close()
                finally:
                    page.close()
                pages.append(recognize(image, index + 1, source_dpi=scale * 72))
    else:
        with Image.open(capture_path) as source:
            if source.width * source.height > MAX_PIXELS_PAGE:
                raise ValueError('capture pixel bound')
            pages.append(recognize(source.copy(), 1))
    return dict(schema=VERSION, input_sha256=actual_hash, pages=pages,
                fax_preprocess_applied=fax_preprocess if capture_type == 'fax' else 'none',
                coordinate_units='normalized image pixels; top-left origin',
                runtime_providers=getattr(reader, 'runtime_providers', None),
                wall_seconds=time.perf_counter() - started)


def capture_inventory(root: Path) -> Iterator[dict]:
    count = 0
    for path in sorted((root / 'docs').glob('*/*/*.json')):
        if path.name.endswith(('.pdf.json', '.csv.json')):
            continue
        receipt = read_json(path, 4 * 1024 * 1024)
        for artifact in receipt.get('artifacts', []):
            if artifact['kind'] != 'capture':
                continue
            count += 1
            if count > MAX_CAPTURES:
                raise ValueError('capture inventory bound')
            yield dict(artifact=artifact, document_id=receipt.get('id', path.stem),
                       split=receipt.get('split'), family=receipt.get('family'))


def run_stage(root: Path, *, output_root: Path | None = None,
              limit: int | None = None, model_dir: Path | None = None,
              gpu: bool = True, timeout_seconds: float = CAPTURE_TIMEOUT_SECONDS,
              backend: str = 'rapidocr', device: str | None = None,
              fax_preprocess: str = 'none') -> dict:
    from ocr_align import align_capture, summarize_metrics
    root = synthetic_root(root)
    output = synthetic_root(output_root or root, writable=True)
    if fax_preprocess not in FAX_PREPROCESSING:
        raise ValueError('unknown fax preprocessing profile')
    if limit is not None and not 1 <= limit <= MAX_CAPTURES:
        raise ValueError('capture limit bound')
    output.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    with gpu_lock():
        reader, engine = make_reader(model_dir, gpu=gpu, backend=backend, device=device)
        engine['preprocessing'] = dict(engine['preprocessing'],
                                       fax_preprocess=dict(FAX_PREPROCESSING[fax_preprocess], profile=fax_preprocess))
        identity = object_hash({k: v for k, v in engine.items() if k != 'startup_seconds'})
        alignment_identity = digest(Path(__file__).with_name('ocr_align.py'))
        manifest_path = output / 'ocr/manifest.json'
        manifest = read_json(manifest_path) if manifest_path.exists() else dict(schema='tickmark-ocr-manifest-1', captures={})
        manifest.setdefault('engines', {})[identity] = engine
        manifest.update(engine=engine, current_engine_identity=identity,
                        preprocessing=engine['preprocessing'])
        metrics, fresh_seconds, fresh_pages, fresh_count, reused = [], 0.0, 0, 0, 0
        for index, item in enumerate(capture_inventory(root)):
            if limit is not None and index >= limit:
                break
            artifact = item['artifact']
            capture = confined(root, artifact['path'])
            sidecar = confined(root, artifact['sidecar'])
            if digest(capture) != artifact['sha256'] or digest(sidecar) != artifact['sidecar_sha256']:
                raise ValueError('capture receipt hash mismatch')
            meta = read_json(sidecar)
            source = confined(root, meta['clean_source']['path'])
            source_sha = digest(source)
            if source_sha != meta['clean_source']['sha256']:
                raise ValueError('clean rendered reference hash mismatch')
            key = artifact['sha256']
            paths = dict(ocr=f'ocr/{key}.json', reference=f'ocr/reference/{source_sha}.json',
                         aligned=f'ocr/aligned/{key}.json')
            cached = manifest['captures'].get(key)
            cache_ok = (cached and cached.get('engine_identity') == identity
                        and cached.get('alignment_identity') == alignment_identity
                        and cached.get('reference_sha256') == source_sha
                        and cached.get('sidecar_sha256') == artifact['sidecar_sha256'])
            if cache_ok:
                cache_ok = all(confined(output, rel).is_file() and digest(confined(output, rel)) == cached['sha256'].get(name)
                               for name, rel in paths.items())
            if cache_ok:
                aligned = read_json(confined(output, paths['aligned']))
                reused += 1
            else:
                attempt_path = confined(output, f'ocr/attempts/{key}.json')
                atomic_json(attempt_path, dict(status='running', input_sha256=key,
                                               timeout_seconds=timeout_seconds, started_unix=time.time()))
                try:
                    with capture_deadline(timeout_seconds, attempt_path):
                        reference_path = confined(output, paths['reference'])
                        reference = printed_reference(source)
                        atomic_json(reference_path, reference)
                        ocr = _ocr_capture(capture, reader=reader, capture_sha256=key,
                                           turn=meta.get('capture', {}).get('turn', 0),
                                           capture_type=meta.get('capture', {}).get('kind'),
                                           fax_preprocess=fax_preprocess)
                        ocr['engine'] = engine
                        ocr['preprocessing'] = dict(engine['preprocessing'],
                                                    fax_preprocess_applied=ocr['fax_preprocess_applied'])
                        aligned = align_capture(ocr, reference)
                except BaseException as exc:
                    atomic_json(attempt_path, dict(status='failed', input_sha256=key,
                                                   error_type=type(exc).__name__))
                    raise
                aligned.update(capture_type=meta.get('capture', {}).get('kind', 'unknown'),
                               document_id=item['document_id'], family=item['family'],
                               engine=engine, engine_identity=identity,
                               preprocessing=ocr['preprocessing'],
                               runtime_providers=ocr.get('runtime_providers'))
                atomic_json(confined(output, paths['ocr']), ocr)
                atomic_json(confined(output, paths['aligned']), aligned)
                manifest['captures'][key] = dict(paths=paths, sha256={name: digest(confined(output, rel)) for name, rel in paths.items()},
                                                engine_identity=identity, alignment_identity=alignment_identity,
                                                engine=engine, preprocessing=ocr['preprocessing'],
                                                reference_sha256=source_sha, sidecar_sha256=artifact['sidecar_sha256'],
                                                source_path=artifact['path'], document_id=item['document_id'])
                atomic_json(manifest_path, manifest)
                atomic_json(attempt_path, dict(status='completed', input_sha256=key))
                fresh_seconds += ocr['wall_seconds']
                fresh_pages += len(ocr['pages'])
                fresh_count += 1
            metrics.append(dict(metrics=aligned['metrics'], capture_type=aligned['capture_type']))
            print(json.dumps(dict(ocr_captures=index + 1, reused=reused, fresh_seconds=round(fresh_seconds, 3))), flush=True)
        report = summarize_metrics(metrics)
        if not metrics:
            raise ValueError('no capture artifacts; no OCR success can be reported')
        report.update(schema='tickmark-ocr-report-1', captures=len(metrics), newly_ocr=fresh_count,
                      reused=reused, fresh_pages=fresh_pages, fresh_ocr_seconds=fresh_seconds,
                      seconds_per_capture=fresh_seconds / fresh_count if fresh_count else None,
                      seconds_per_page=fresh_seconds / fresh_pages if fresh_pages else None,
                      estimated_3000_capture_seconds=3000 * fresh_seconds / fresh_count if fresh_count else None,
                      estimated_150_capture_seconds=150 * fresh_seconds / fresh_count if fresh_count else None,
                      wall_seconds=time.perf_counter() - started, engine=engine,
                      sample_policy='sorted receipt order; not a representative quality estimate')
        atomic_json(output / 'reports/ocr_metrics.json', report)
        return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path)
    parser.add_argument('--output-root', type=Path)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--model-dir', type=Path)
    parser.add_argument('--cpu', action='store_true')
    parser.add_argument('--prefetch', action='store_true')
    parser.add_argument('--timeout-seconds', type=float, default=CAPTURE_TIMEOUT_SECONDS)
    parser.add_argument('--backend', choices=('rapidocr', 'easyocr'), default='rapidocr')
    parser.add_argument('--device', choices=('cpu', 'cuda', 'directml'))
    parser.add_argument('--fax-preprocess', choices=tuple(FAX_PREPROCESSING), default='none')
    args = parser.parse_args()
    if args.cpu and args.device not in (None, 'cpu'):
        parser.error('--cpu conflicts with an accelerated --device')
    device = 'cpu' if args.cpu else args.device
    if args.prefetch:
        with gpu_lock():
            _, engine = make_reader(args.model_dir, gpu=not args.cpu, prefetch=True,
                                    backend=args.backend, device=device)
        print(json.dumps(engine))
    else:
        if args.root is None:
            parser.error('--root is required except during --prefetch')
        report = run_stage(args.root, output_root=args.output_root, limit=args.limit,
                           model_dir=args.model_dir, gpu=not args.cpu, timeout_seconds=args.timeout_seconds,
                           backend=args.backend, device=device, fax_preprocess=args.fax_preprocess)
        print(json.dumps(report))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
