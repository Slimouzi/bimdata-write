"""Client HTTP BIMData **écriture**, config-agnostique.

``BIMDataWriteClient`` hérite de ``bimdata_read.BIMDataReadClient`` (lecture :
auth, session, transport ``GET``, routes ``get_*``) et ajoute le transport
d'écriture ``_post`` + des **méthodes nommées** pour chaque endpoint écrit —
plus aucun ``_post`` brut côté appelant.

Périmètre v0.1 : classifications (création + affectation), property sets, BCF
full-topic (BCF + Smart Views). Aucune logique métier I3F, aucun ``WritePlan``,
``dry_run``, journal ou sandbox : ces garde-fous restent dans ``audit-bim-i3f``.
"""

from __future__ import annotations

from typing import Any

from bimdata_read.client import BIMDataAuthError, BIMDataReadClient

__all__ = ["BIMDataWriteClient", "BIMDataAuthError"]


class BIMDataWriteClient(BIMDataReadClient):
    """Client BIMData **lecture + écriture** config-agnostique.

    Hérite toute la lecture de :class:`bimdata_read.BIMDataReadClient` et ajoute
    les écritures (transport ``_post`` + méthodes nommées). L'auth, la session et
    la cible (cloud/project/model) sont celles du client lecture.
    """

    # ── Transport d'écriture ─────────────────────────────────────────────────

    def _post(self, path: str, json: Any, timeout: int | None = None) -> Any:
        """POST authentifié JSON → JSON décodé.

        Returns:
            Réponse JSON décodée, ``None`` si 204 No Content, ou la chaîne brute
            si la réponse n'est pas du JSON parseable.

        Raises:
            BIMDataAuthError: Statut 401/403.
            requests.HTTPError: Autres statuts 4xx/5xx.
        """
        resp = self.session.post(self._url(path), json=json, timeout=(timeout or self.timeout))
        if resp.status_code in (401, 403):
            raise BIMDataAuthError(f"BIMData {resp.status_code} on {path}")
        resp.raise_for_status()
        if not resp.content:
            return None
        try:
            return resp.json()
        except Exception:
            return resp.text

    def _delete(self, path: str, timeout: int | None = None) -> None:
        """DELETE authentifié (204 No Content attendu).

        Raises:
            BIMDataAuthError: Statut 401/403.
            requests.HTTPError: Autres statuts 4xx/5xx.
        """
        resp = self.session.delete(self._url(path), timeout=(timeout or self.timeout))
        if resp.status_code in (401, 403):
            raise BIMDataAuthError(f"BIMData {resp.status_code} on {path}")
        resp.raise_for_status()

    # ── Classifications ──────────────────────────────────────────────────────

    def create_classification(self, *, name: str, notation: str, title: str | None = None) -> dict:
        """Crée une classification au niveau projet.

        ``POST /cloud/{cloud}/project/{project}/classification``

        Args:
            name: Système de classification (``Pset``/référentiel, champ ``name``).
            notation: Code de la classification (champ ``notation``).
            title: Libellé lisible (champ ``title``).

        Returns:
            La classification créée (dict incluant son ``id``).
        """
        return self._post(
            self._project_path("/classification"),
            {"name": name, "notation": notation, "title": title},
        )

    def assign_classification_elements(self, relations: list[dict]) -> Any:
        """Affecte des classifications à des éléments, en **bulk**.

        ``POST /cloud/{cloud}/project/{project}/model/{model}/classification-element``

        Args:
            relations: Liste de relations, **passée telle quelle** dans le body.
                Forme historique produite par ``audit-bim-i3f``
                (``classifier/applier.py``) :
                ``{"element_uuid": <guid>, "classification_id": <id>}``.

        Returns:
            Réponse brute de l'API (souvent 201/204).
        """
        return self._post(self._model_path("/classification-element"), relations)

    # ── Property sets ────────────────────────────────────────────────────────

    def write_element_propertyset(self, element_uuid: str, payload: dict) -> Any:
        """Écrit un property set sur un élément.

        ``POST /cloud/{cloud}/project/{project}/model/{model}/element/{uuid}/propertyset``

        Args:
            element_uuid: GlobalId IFC de l'élément cible.
            payload: Property set ``{name, properties: [...]}``.
        """
        return self._post(self._model_path(f"/element/{element_uuid}/propertyset"), payload)

    # ── BCF (BCF Topics + Smart Views) ───────────────────────────────────────

    def create_bcf_full_topic(self, payload: dict) -> dict:
        """Crée un BCF Topic + Viewpoints en une requête.

        ``POST /bcf/2.1/projects/{project}/full-topic``. Inclure
        ``"format": "bimdata-smartview"`` dans le body cible le panneau Smart
        Views du viewer (sinon issue BCF classique).

        Timeout généreux : un topic « Vue d'ensemble » peut porter plusieurs
        milliers d'UUIDs en selection + coloring.
        """
        return self._post(
            f"/bcf/2.1/projects/{self.project_id}/full-topic",
            payload,
            timeout=240,
        )

    def delete_bcf_topic(self, guid: str) -> None:
        """Supprime un BCF topic par ``guid``.

        ``DELETE /bcf/2.1/projects/{project}/topics/{guid}``. Une Smart View
        **est** un topic BCF (``format=bimdata-smartview``) : elle se supprime par
        le même endpoint (cf. :meth:`delete_smart_view`).
        """
        self._delete(f"/bcf/2.1/projects/{self.project_id}/topics/{guid}")

    def delete_smart_view(self, guid: str) -> None:
        """Supprime une Smart View par ``guid`` — même ressource/endpoint qu'un
        topic BCF (alias sémantique de :meth:`delete_bcf_topic`)."""
        self.delete_bcf_topic(guid)
