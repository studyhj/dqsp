import json
from pathlib import Path


class ProgressTracker:
    def __init__(self, output_dir: str | Path):
        self.state_file = Path(output_dir) / "progress.json"
        self._state: dict = self._load()

    def _load(self) -> dict:
        if self.state_file.exists():
            try:
                return json.loads(self.state_file.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save(self) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8")

    def is_done(self, file_md5: str) -> bool:
        return self._state.get(file_md5, {}).get("status") == "done"

    def mark_done(self, file_md5: str, file_name: str) -> None:
        self._state[file_md5] = {"status": "done", "name": file_name}
        self._save()

    def reset(self) -> None:
        self._state = {}
        if self.state_file.exists():
            self.state_file.unlink()
