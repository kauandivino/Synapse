"""Ponto de entrada da função Python no Vercel.

O pacote ``aegis`` vive em ``backend/``; a base de conhecimento em ``knowledge/``.
"""

import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

from aegis.api.app import create_app  # noqa: E402

app = create_app()
