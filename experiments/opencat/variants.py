"""S3 description ablation using exact local taxonomy field boundaries."""
from functools import lru_cache
from pathlib import Path
from experiments.opencat.reranker import SUFFIX

@lru_cache(maxsize=1)
def category_labels() -> dict[str, str]:
    import yaml
    labels = {}
    train_taxonomies = ('guide23','schedc','t2125','delaware-mcc','dc-mcc','ct-expcat','la-exptype')
    for name in train_taxonomies:
        path = Path(__file__).parent/'taxonomy'/(name+'-v1.yaml')
        for cat in yaml.safe_load(path.read_text(encoding='utf-8'))['categories']:
            for label, description in [(cat['label'],cat['description']),
                    ('Account: '+cat['label'],'Includes: '+cat['description'])]:
                key = label+': '+description
                if key in labels and labels[key] != label:
                    raise ValueError('Ambiguous taxonomy description boundary')
                labels[key] = label
    return labels

def without_description(text: str) -> str:
    head, sep, document = text.rpartition("\n<Document>: ")
    if not sep or not document.endswith(SUFFIX):
        raise ValueError("Orientation A document required")
    category = document[:-len(SUFFIX)]
    if category not in category_labels():
        raise ValueError('Unknown frozen category text; cannot strip description safely')
    return head + sep + category_labels()[category] + SUFFIX
