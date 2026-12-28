"""Pasa los tests con el Python de Blender, que trae mathutils. pytest sale del entorno de Tools/geo.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/tests/run.py [-- test_trees.py …]
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parents[1] / "geo" / ".venv" / "Lib" / "site-packages"))

import pytest  # noqa: E402

chosen = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [""]
if code := pytest.main(["-q", "-p", "no:cacheprovider", *(str(HERE / name) for name in chosen)]):
    raise RuntimeError(f"Los tests han fallado: {code}")
