"""Sintaka - penerjemah Python <-> syntax buatan Sintaka."""

from .errors import ConversionError
from .to_python import to_python
from .to_sintaka import to_sintaka

__all__ = ["ConversionError", "to_python", "to_sintaka", "__version__"]
__version__ = "1.0.0"
