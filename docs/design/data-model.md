# Data model

Modello concettuale. Lo stato è definito da `US-002`, il rapporto di verifica da `US-005`.

- **Progetto 3D:** nome univoco, descrizione, stato. Corrisponde a `projects/<nome>/`.
- **Specifiche:** una per progetto; misure in millimetri con tolleranza, assunzioni accettate, vincoli, criteri di verifica, conferma del maker.
- **Sorgente:** un file `model.sc` per progetto, con parametri collegati alle misure delle specifiche.
- **Verifica:** elenco dei controlli con valore atteso, valore misurato ed esito; identifica le versioni di specifiche e sorgente esaminate.
- **Export:** file STL, 3MF e STEP derivati dal sorgente, ignorati da git.

## Cartella di progetto

`uv run agent-3d new <nome>` crea la struttura standard:

```text
projects/<nome>/
├── specs.toml   specifiche da compilare
├── notes.md     note libere del maker e dell'agente
├── exports/     STL, 3MF e STEP rigenerabili; in git resta solo .gitkeep
└── model.sc     sorgente SolidCraft, creato dalla modellazione e non da `new`
```

- **Nome:** solo kebab-case, cioè lettere minuscole senza accenti, cifre e trattini singoli tra le parole (`staffa-mensola`). Ogni altro nome è rifiutato con la proposta della forma corretta, se esiste, senza conversione automatica. La regola è la stessa per `new` e `use`.
- **Creazione:** un nome non valido o già presente in `projects/` è un errore e non modifica nulla; se la scrittura fallisce a metà, la cartella parziale viene rimossa.

## Specifiche (`specs.toml`)

Un solo file TOML, leggibile con `tomllib` della libreria standard:

| Chiave | Contenuto |
| --- | --- |
| `unit` | sempre `"mm"` |
| `description` | breve descrizione del pezzo |
| `[measures]` | misure fornite dal maker: `nome = { value = …, tolerance = … }`, con la tolleranza come scarto ammesso (±) |
| `[assumptions]` | misure proposte dall'agente e accettate dal maker: stessi campi più `reason`, il motivo |

Un progetto nuovo non contiene misure: gli esempi sono solo nei commenti. La rappresentazione di vincoli, criteri di verifica e conferma del maker è definita da `US-003`.
