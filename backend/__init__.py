"""Recallic backend."""
import os as _os

# The server version (OpenAPI, /health). SDK and integration docs say "server 0.2.5 or newer" for mode= and timestamp=.
__version__ = "0.2.6"

# The project was called Recallix before; settings named RECALLIX_* still work (RECALLIC_* wins when both are set).
for _k, _v in list(_os.environ.items()):
    if _k.startswith("RECALLIX_") and ("RECALLIC_" + _k[9:]) not in _os.environ:
        _os.environ["RECALLIC_" + _k[9:]] = _v

# Without torch (embedded mode runs the models with ONNX Runtime), transformers prints "PyTorch was not found. Models
# won't be available ..." on import, which reads as broken although nothing needs torch. That line is an advisory
# warning; this switches advisory warnings off unless the environment already says otherwise. Set before any import
# of transformers, which only happens below this package.
_os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
