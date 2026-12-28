# Licenza d'uso

Required Notice: Copyright Toto Antonio Castaldi (https://github.com/toto-castaldi/agent-3d-designer)

Il materiale di questo repository è a **uso libero non commerciale**: puoi usarlo, modificarlo e condividerlo gratuitamente, citando l'autore, purché non serva a guadagnarci. Per un uso commerciale, per esempio vendere i pezzi stampati o i file, serve prima un accordo con l'autore, che può dare il permesso o chiedere una quota: [apri una issue](https://github.com/toto-castaldi/agent-3d-designer/issues/new).

Questo riassunto non sostituisce le licenze: valgono i loro testi.

## Quale licenza vale

| Materiale | Dove | Licenza |
| --- | --- | --- |
| Codice, test, skill del progetto e configurazione | `src/`, `tests/`, `.github/`, le skill `collect-specs`, `export-part`, `model-part`, `new-project`, `update-showcase` e `verify-part` in `.agents/skills/`, i file di configurazione | [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.md) |
| Progetti 3D, compresi render ed export che se ne ricavano | `projects/` | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) |
| Foto, render, modelli 3D e testi della vetrina | `showcase/toto-castaldi/` e il sito che ne deriva | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) |
| Documentazione e backlog | `README.md`, `CHANGELOG.md`, `AGENTS.md`, `CLAUDE.md`, `docs/`, `backlog/` | [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt) |

Per citare l'autore bastano il nome, il collegamento al repository, quello alla licenza e l'indicazione delle eventuali modifiche. Per esempio: «Supporto Puckman di Toto Antonio Castaldi, https://github.com/toto-castaldi/agent-3d-designer, CC BY-NC 4.0, modificato».

## Che cosa è escluso

- **`model-viewer`** (`src/agent_3d_designer/assets/model-viewer.min.js`, anche nel sito): componente di terzi con licenza [Apache 2.0](src/agent_3d_designer/assets/model-viewer.LICENSE).
- **File di [agile-project-template](https://github.com/toto-castaldi/agile-project-template):** `docs/PROCESS.md`, `docs/PROCESS-PARALLEL.md`, `docs/process/`, `.agents/tools/`, `.pi/extensions/`, `.gitattributes`, i modelli `_TEMPLATE.md` e le skill di `.agents/skills/` non elencate sopra. Le loro condizioni sono quelle del repository del template.
- **Progetti di altri maker:** in una copia del repository, i progetti e le voci della vetrina creati da un altro maker sono suoi, e le condizioni le decide lui. Questo file vale per il materiale del repository originale.
- **Programmi e librerie esterni**, come SolidCraft e le dipendenze Python: mantengono la propria licenza.
