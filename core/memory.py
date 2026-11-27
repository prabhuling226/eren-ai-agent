import json
from config import MEMORY_FILE

def _default():
    return {"facts": []}

def load_memory():
    if not MEMORY_FILE.exists():
        return _default()
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return _default()

def save_memory(mem):
    MEMORY_FILE.write_text(json.dumps(mem, indent=2, ensure_ascii=False), encoding="utf-8")

def add_fact(fact: str):
    mem = load_memory()
    fact = fact.strip()
    if fact and fact not in mem["facts"]:
        mem["facts"].append(fact)
        save_memory(mem)

def get_facts():
    return load_memory()["facts"]