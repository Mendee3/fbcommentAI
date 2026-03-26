import json

from app.meta_sync import meta_sync_service


if __name__ == "__main__":
    print(json.dumps(meta_sync_service.sync(), indent=2))
