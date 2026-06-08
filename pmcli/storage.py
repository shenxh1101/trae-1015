import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional


class JSONStorage:
    def __init__(self, data_dir: Optional[str] = None):
        if data_dir is None:
            data_dir = os.path.join(str(Path.home()), ".pmcli")
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.files = {
            "projects": os.path.join(self.data_dir, "projects.json"),
            "tasks": os.path.join(self.data_dir, "tasks.json"),
            "sprints": os.path.join(self.data_dir, "sprints.json"),
            "config": os.path.join(self.data_dir, "config.json"),
        }
        
        for file_path in self.files.values():
            if not os.path.exists(file_path):
                self._init_file(file_path)
    
    def _init_file(self, file_path: str):
        if file_path.endswith("config.json"):
            default_config = {
                "default_view": "list",
                "reminder_time": "09:00",
                "export_format": "json",
                "current_project_id": None
            }
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(default_config, f, indent=2, ensure_ascii=False)
        else:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump([], f, indent=2, ensure_ascii=False)
    
    def load(self, key: str) -> Any:
        file_path = self.files.get(key)
        if not file_path or not os.path.exists(file_path):
            return [] if key != "config" else {}
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def save(self, key: str, data: Any):
        file_path = self.files.get(key)
        if not file_path:
            raise ValueError(f"Unknown storage key: {key}")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def append(self, key: str, item: Dict[str, Any]):
        data = self.load(key)
        data.append(item)
        self.save(key, data)
    
    def update(self, key: str, item_id: str, updates: Dict[str, Any]) -> bool:
        data = self.load(key)
        for i, item in enumerate(data):
            if item.get("id") == item_id:
                data[i].update(updates)
                self.save(key, data)
                return True
        return False
    
    def delete(self, key: str, item_id: str) -> bool:
        data = self.load(key)
        new_data = [item for item in data if item.get("id") != item_id]
        if len(new_data) != len(data):
            self.save(key, new_data)
            return True
        return False
    
    def get(self, key: str, item_id: str) -> Optional[Dict[str, Any]]:
        data = self.load(key)
        for item in data:
            if item.get("id") == item_id:
                return item
        return None
    
    def filter(self, key: str, **filters) -> List[Dict[str, Any]]:
        data = self.load(key)
        result = []
        for item in data:
            match = True
            for k, v in filters.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                result.append(item)
        return result


storage = JSONStorage()
