"""One model-independent output extractor, version bench-json-1."""
import json
import re


def extract(content: str) -> dict:
    def reject(value: str) -> None:
        raise ValueError('non-finite JSON constant')
    def loads(text: str):
        return json.loads(text, parse_constant=reject)
    try:
        value = loads(content)
        strict = isinstance(value, dict)
    except (ValueError, TypeError, RecursionError):  # deeply nested degenerate output
        strict = False
    text = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'```(?:json)?\s*|```', '', text, flags=re.IGNORECASE)
    start = None
    depth = 0
    quoted = escaped = False
    prediction = {}
    parsed = False
    for i, char in enumerate(text):
        if start is None:
            if char == '{': start, depth = i, 1
            continue
        if quoted:
            if escaped: escaped = False
            elif char == '\\': escaped = True
            elif char == '"': quoted = False
        elif char == '"': quoted = True
        elif char == '{': depth += 1
        elif char == '}':
            depth -= 1
            if depth == 0:
                try:
                    prediction = loads(text[start:i+1])
                    parsed = isinstance(prediction, dict)
                except (ValueError, RecursionError):
                    pass
                break
    return {'prediction': prediction, 'strict_json_valid': strict, 'extracted_json_valid': parsed,
            'extractor_version': 'bench-json-1'}
