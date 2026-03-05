import os

PORT = int(os.environ.get("STUB_PORT", 8080))
DATA_DIR = os.environ.get("STUB_DATA_DIR", os.path.dirname(__file__))
CSV_FILE = os.environ.get("STUB_CSV", os.path.join(DATA_DIR, "stubs.csv"))
EXECUTORS_DIR = os.path.join(DATA_DIR, "executors")
RESOURCE_DIR = os.path.join(DATA_DIR, "resources")
