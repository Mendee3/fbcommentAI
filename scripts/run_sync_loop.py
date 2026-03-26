import json
import time

from app.config import settings
from app.meta_sync import MetaSyncError, meta_sync_service


if __name__ == "__main__":
    while True:
        try:
            print(json.dumps(meta_sync_service.sync(), indent=2))
        except MetaSyncError as exc:
            print(f"sync error: {exc}")
        time.sleep(settings.sync_interval_seconds)
