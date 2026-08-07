# bimdata-write

Noyau d'**écriture** de l'API BIMData, extrait du MCP `audit-bim-i3f`.

Fournit `BIMDataWriteClient` — client HTTP config-agnostique qui **hérite de la
lecture** (`bimdata_read.BIMDataReadClient`) et ajoute le transport d'écriture
`_post` + une **méthode nommée par endpoint** (plus aucun `_post` brut chez
l'appelant) :

| Méthode | Endpoint |
|---|---|
| `create_classification(name, notation, title)` | `POST …/project/{p}/classification` |
| `assign_classification_elements(relations)` | `POST …/model/{m}/classification-element` |
| `write_element_propertyset(element_uuid, payload)` | `POST …/model/{m}/element/{uuid}/propertyset` |
| `create_bcf_full_topic(payload)` | `POST /bcf/2.1/projects/{p}/full-topic` |

**Hors périmètre** (par conception) : logique métier I3F, `WritePlan`, `dry_run`,
journal d'écritures, sandbox, `ensure_writes_allowed` — restent dans
`audit-bim-i3f`.

## Dépendances

`bimdata-read` (lecture + `bim-core` transitivement ; résolus via tags Git — non
publiés sur PyPI).

## Installation (dev)

```bash
pip install "git+https://github.com/Slimouzi/bim-core.git@bim-core-v0.4.0"
pip install "git+https://github.com/Slimouzi/bimdata-read.git@bimdata-read-v0.1.10"
pip install -e /path/to/bimdata-write
```

## Provenance & parité

Extrait de `audit-bim-i3f` (référence gelée `legacy-i3f-mcp-v1`). Chaque méthode
reproduit l'URL et le payload de l'appel `_post` d'origine (parité).
