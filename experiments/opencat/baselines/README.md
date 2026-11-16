
Run from F:/projects/flab-main with the CUDA environment:

    F:/projects/finance-models-data/opencat/day0-env/Scripts/python.exe -m experiments.opencat.baselines.run_day0 --out F:/projects/finance-models-data/opencat/day0 --resume

Each runner verifies the frozen input manifest before reading episodes. Predictions
and timing metadata go outside the freeze. Reranker throughput excludes model load
and includes tokenization, forward passes and output writes. Candidates of each
episode form one batch; max length defaults to 1024. Long query bodies truncate
before the official suffix. p_correct uses softmax of yes-minus-no logits; scores
use the official binary P(yes). Select 8bit/4bit explicitly with --precision if
4B bf16 exceeds available memory (requires bitsandbytes); metadata records it.
Resume requires the same input/configuration. Do not change flags or weights while
resuming. The metadata captures the manifest hash and runner hash.

TF-IDF fits only Delaware train agencies AND train vendors using public-map-1,
and skips native/unseen taxonomy episodes. Absent training categories receive
zero probability. This is one guide23 taxonomy, not a universal classifier.

9B uses the existing llama.cpp b11972 Q4_K_M weights, no downloads. H3's evidence
instruction is adapted to business transactions; classifier-preference language
is removed because there is no classifier proposal. It makes three sequential grammar-constrained best-candidate choices without
replacement for meaningful top-3. Remaining candidates tie at zero; probabilities
are null. This adapts H3's single-number response without free-form parsing. The deterministic SHA256 order
selects at most 3,000 IDs, persisted beside predictions. --max-episodes restricts
the input before that selection for smoke runs. Server startup and cleanup are
owned by this process, and it refuses an occupied port.

The shared scorer counts omissions as wrong on full-set metrics. Never interpret
its native TF-IDF values or capped-9B full-set values as eligible accuracy.
Paired comparisons use only shared predicted IDs. No calibrator is fitted here.
