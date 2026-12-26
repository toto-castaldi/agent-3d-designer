# Data model

Modello concettuale. Formati e nomi dei file sono definiti da `US-001`, lo stato da `US-002`, il rapporto di verifica da `US-005`.

- **Progetto 3D:** nome univoco, descrizione, stato. Corrisponde a `projects/<nome>/`.
- **Specifiche:** una per progetto; misure in millimetri con tolleranza, assunzioni accettate, vincoli, criteri di verifica, conferma del maker.
- **Sorgente:** un file `.sc` per progetto, con parametri collegati alle misure delle specifiche.
- **Verifica:** elenco dei controlli con valore atteso, valore misurato ed esito; identifica le versioni di specifiche e sorgente esaminate.
- **Export:** file STL, 3MF e STEP derivati dal sorgente, ignorati da git.
