---
name: model-part
description: Modella in SolidCraft il pezzo di un progetto 3D partendo dalle specifiche confermate, ne mostra i render e lo corregge a parole agendo sui parametri di projects/<nome>/model.sc. Da usare quando l'utente chiede di modellare, disegnare o costruire un pezzo, di vederne l'aspetto, o di correggere misure o forma di un modello esistente.
---

# Modellare e correggere un pezzo

La modellazione non è un item del backlog: non servono branch, item o commit. La geometria si crea e si modifica solo con gli strumenti MCP `solidcraft`, nel sorgente `projects/<nome>/model.sc`; non usare `solidcraft-cli` dalla shell e non modificare mai un export.

## 1. Controllare le specifiche

```bash
uv run agent-3d check-specs <nome>
```

Se il comando fallisce **fermati**: non creare né modificare il modello, nemmeno in bozza. Di' al maker che le specifiche non sono confermate e che cosa manca, e prosegui con la skill `collect-specs`. Confermare spetta al maker: non eseguire `confirm-specs` per sbloccarti.

## 2. Collegare SolidCraft al progetto

Il server MCP scrive solo nel progetto attivo, scritto in `.active-project`. Se non è `<nome>`, o se gli strumenti `solidcraft` mancano, esegui `uv run agent-3d use <nome>`, chiedi al maker di riconnettere il server MCP (Claude Code: `/mcp`; pi: riaprire l'agente) e attendi. `uv run agent-3d mcp < /dev/null` mostra il motivo se il server non parte.

## 3. Modellare

1. Leggi `projects/<nome>/specs.toml` e la guida della versione installata: `skill_reference` con `{"skill": "solidcraft-modeling"}`, oppure `"solidcraft-editing"` per un modello esistente.
2. Se `model.sc` esiste, aprilo con `doc.open` e modificalo: non ricostruirlo da zero.
3. Crea un parametro per **ogni** misura e assunzione del pezzo, con lo stesso nome e valore delle specifiche e unità esplicita: `parameters.add {"name": "larghezza", "expression": "80 mm"}`, oppure `"20 deg"` per un angolo (`unit = "deg"`), da usare così com'è in `sin`, `cos` e `tan`. Le misure in `[object]` non diventano parametri: il pezzo segue le quote che ne derivano.
4. Costruisci la geometria con espressioni di quei parametri (`"larghezza/2"`), anche per posizioni, raggi e distanze: un numero scritto in chiaro non segue le correzioni. Sono ammessi parametri derivati (`"larghezza - 2*spessore"`) e conteggi senza unità.
5. Se serve una misura che le specifiche non hanno, non sceglierla tu: fermati, chiedila al maker con la skill `collect-specs` e riprendi dopo la nuova conferma.
6. Misura ingombro e posizioni e confrontali con le specifiche: un comando riuscito non prova che il pezzo sia corretto.
7. Salva con `file.save` in `projects/<nome>/model.sc`.

## 4. Controllare e mostrare, a ogni iterazione

Dopo ogni salvataggio, anche per una correzione piccola:

```bash
uv run agent-3d check-model <nome>
uv run agent-3d render <nome>
```

- `check-model` elenca le differenze tra parametri e specifiche. Correggi il modello e ripeti finché passa; non cambiare le specifiche per farlo passare.
- `render` crea le immagini in `projects/<nome>/renders/` e ne stampa i percorsi. Guardale tu per primo: se la forma non è quella descritta, correggi prima di mostrarla.

Poi scrivi al maker: che cosa hai fatto, le misure principali, i percorsi dei render da aprire (almeno `iso.png`), e chiedi che cosa correggere. Non dire che il pezzo è verificato o pronto per la stampa: quando il maker è soddisfatto, prosegui con la skill `verify-part`.

## 5. Correggere

- **Cambia una misura** («più larga di 5 mm»): prima le specifiche, poi il modello.
  1. Aggiorna il valore in `specs.toml` con la skill `collect-specs`, mostra valore vecchio e nuovo e chiedi la conferma. Se la richiesta non dà un valore («un po' più larga»), proponine uno e attendi che il maker lo accetti.
  2. Dopo il sì esegui `confirm-specs`.
  3. Cambia **solo il parametro** con `parameters.change`: non toccare le feature e non ricostruire il pezzo.
- **Cambia la forma senza misure nuove** (per esempio spostare un foro sull'altro lato): modifica il modello. Se la descrizione o un criterio non sono più veri, aggiorna anche le specifiche e chiedi la conferma.
- **Servono misure nuove** (per esempio un raccordo): passa da `collect-specs`, poi aggiungi parametro e geometria.

Dopo la modifica controlla che nessuna feature sia in errore, salva e ripeti il punto 4.
