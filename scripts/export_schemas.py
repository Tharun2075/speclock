"""Write schemas/<Model>.json from src/speclock/schemas.py. usage: python scripts/export_schemas.py"""
import json, pathlib
from speclock.schemas import ALL_MODELS

out = pathlib.Path(__file__).resolve().parents[1] / "schemas"
out.mkdir(exist_ok=True)
for name, model in ALL_MODELS.items():
    (out / f"{name}.json").write_text(json.dumps(model.model_json_schema(), indent=2) + "\n")
    print("wrote", f"schemas/{name}.json")
