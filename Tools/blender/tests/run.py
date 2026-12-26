"""Pasa los tests con el Python de Blender, que trae mathutils. pytest sale del entorno de Tools/geo.

blender -b --factory-startup --python-exit-code 1 -P Tools/blender/tests/run.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parents[1] / "geo" / ".venv" / "Lib" / "site-packages"))

import pytest  # noqa: E402

if code := pytest.main(["-q", "-p", "no:cacheprovider", str(HERE)]):
    raise RuntimeError(f"Los tests han fallado: {code}")
