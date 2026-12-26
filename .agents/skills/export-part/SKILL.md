---
name: export-part
description: Esporta in STL, 3MF e STEP il modello verificato di un progetto 3D, nella cartella projects/<nome>/exports/. Da usare quando l'utente chiede di esportare un pezzo, di avere i file per lo slicer o per un altro CAD, o di rigenerare gli export di un progetto.
---

# Esportare un pezzo

L'export non è un item del backlog: non servono branch, item o commit. I file nascono solo dal comando: non esportare con gli strumenti MCP `solidcraft`, non modificare a mano un export e non aggiungerlo a git.

## 1. Esportare

```bash
uv run agent-3d export <nome>
```

Il comando controlla che la verifica sia valida e superata, elimina gli export precedenti, scrive i file, li rilegge e ne confronta ingombro e volume con il modello.

## 2. Se è rifiutato

Riferisci il motivo al maker e non aggirarlo:

- **Specifiche da completare o confermare:** skill `collect-specs`.
- **Manca il modello:** skill `model-part`.
- **Verifica assente, non più valida o non superata:** skill `verify-part`, poi ripeti l'export. Non scrivere mai a mano `verification.toml`.
- **I file non corrispondono al modello:** nessun file è stato pubblicato. Mostra le differenze elencate; non cambiare le tolleranze.
- **Nome di un corpo non utilizzabile:** proponi un nome nuovo, rinomina il corpo con `model-part` e ripeti la verifica.

Se il messaggio dice che in `exports/` ci sono file di un export precedente, avvisa il maker di non usarli.

## 3. Riferire

Indica i percorsi stampati dal comando, con ingombro e volume: STL o 3MF per lo slicer, STEP per un altro CAD. Con più corpi c'è un file per corpo in ogni formato. L'STL non contiene l'unità: se lo slicer la chiede, sono millimetri. Slicing e stampa restano al maker.
