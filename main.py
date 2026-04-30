import importlib.util
from pathlib import Path

# Wrapper to expose the FastAPI `app` defined in venv/main.py
# This lets the repository contain a runnable entrypoint while keeping
# the development copy inside the git-ignored `venv/` folder.
venv_main = Path(__file__).resolve().parent / "venv" / "main.py"
spec = importlib.util.spec_from_file_location("venv_main", str(venv_main))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
app = module.app
