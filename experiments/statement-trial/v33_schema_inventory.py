import importlib.util
for name in ('fastjsonschema','jsonschema'):print(name, bool(importlib.util.find_spec(name)))
