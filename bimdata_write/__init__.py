"""bimdata-write — noyau d'ÉCRITURE de l'API BIMData.

Client d'écriture config-agnostique (hérite de la lecture ``bimdata-read``) avec
une **méthode nommée par endpoint** : classifications, property sets, BCF
full-topic. Aucune logique métier I3F, aucun garde-fou d'intention (WritePlan,
dry_run, journal, sandbox) — ceux-ci restent dans ``audit-bim-i3f``.
"""

from __future__ import annotations

from .client import BIMDataAuthError, BIMDataWriteClient

__all__ = ["BIMDataWriteClient", "BIMDataAuthError"]

__version__ = "0.1.1"
