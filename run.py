# @Author : luca
import sys
from pathlib import Path

import pytest

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    raise SystemExit(pytest.main([str(root / "test_api.py"), "-q",
                                  "--alluredir", str(root / "report/results"),
                                  "--clean-alluredir", *sys.argv[1:]]))
