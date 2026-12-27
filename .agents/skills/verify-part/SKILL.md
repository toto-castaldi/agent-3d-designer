---
name: verify-part
description: Verifica il modello di un progetto 3D rispetto alle specifiche confermate, misurandolo con SolidCraft, e ne guarda i render; scrive il rapporto in projects/<nome>/verification.toml. Da usare quando l'utente chiede di verificare, controllare o misurare un pezzo modellato, o di sapere se è pronto per la stampa.
---

# Verificare un pezzo

La verifica non è un item del backlog: non servono branch, item o commit. Tu scegli **come** misurare; i valori misurati vengono sempre da SolidCraft. Non scrivere mai a mano `verification.toml` e non dichiarare superato ciò che il rapporto non dà per superato.

## 1. Controllare le premesse

```bash
uv run agent-3d check-model <nome>
```

Se fallisce per le specifiche passa alla skill `collect-specs`, se fallisce per il modello a `model-part`.

## 2. Scrivere le interrogazioni

In `projects/<nome>/checks.toml` scrivi una sezione per **ogni** `[[criteria]]` di `specs.toml`, con `measure` e `check` copiati identici:

```toml
[[checks]]
measure = "spessore"
check = "spessore della base"
query = "distance"
faces = ["F1:-z", "F1:+z"]
```

| `query` | Chiavi | Misura |
| --- | --- | --- |
| `size` | `axis = "x"`, `"y"` o `"z"` | ingombro |
| `distance` | `faces`, due | distanza tra facce piane parallele o assi di cilindri: spessori, profondità, posizione e interasse dei fori |
| `angle` | `faces`, due, piane o cilindriche | angolo in gradi tra le due facce, solo per misure con `unit = "deg"` |
| `diameter`, `radius` | `faces`, una o più, cilindriche | perni, sedi, raccordi |
| `hole_diameter` | `features` e `count`, il numero di fori attesi | fori, con il nome della feature che li crea |
| `min_thickness` | nessuna | spessore minimo di tutto il pezzo |

Con più corpi aggiungi `body = "<nome del corpo>"`.

- **Nomi:** leggili dal modello aperto con `call_command` di `solidcraft`: `model.faces {"body": "Body1"}` per le facce, `inspect.holes` per feature e fori. Il server lavora solo sul progetto attivo: se manca, segui il punto 2 di `model-part`.
- **Che cosa misurare:** ciò che dice il criterio, nel punto che dice. Se un criterio riguarda più elementi («i quattro fori»), indicali tutti.
- **Angoli:** tra due facce piane `angle` dà l'apertura, cioè l'angolo dello spigolo in cui si incontrano; con la faccia opposta di una delle due dà il supplementare (110 invece di 70). Tra una faccia e l'asse di un cilindro dà l'angolo con il piano: 90 se l'asse è perpendicolare alla faccia. Quindi un foro inclinato di 20 gradi dalla verticale misura 70 rispetto alla base e 20 rispetto al fianco verticale verso cui pende, o a un asse verticale. Scegli le facce nominate dal criterio; se non dice quali, chiariscilo con `collect-specs`.
- **Oggetto da accoppiare:** le misure in `[object]` non si verificano e non compaiono nel rapporto: non segnalarle come mancanti.
- **Mai far tornare i conti:** non scegliere un'altra faccia o un'altra interrogazione perché dà il valore atteso. Se un criterio non si può misurare con queste interrogazioni, non scrivere la sezione: risulterà «non eseguito». Dillo al maker.

Se il file esiste, controlla che corrisponda ancora ai criteri e al modello.

## 3. Misurare

```bash
uv run agent-3d verify <nome>
```

- **Non superato:** correggi il modello con la skill `model-part` e ripeti. Se è sbagliata la specifica, decide il maker con `collect-specs`. Non allargare una tolleranza di tua iniziativa.
- **Non eseguito:** leggi il motivo. Se manca il criterio di una misura, aggiungilo con `collect-specs` e fai confermare; se è sbagliata l'interrogazione, correggila.

## 4. Guardare i render

`verify` rigenera le immagini in `projects/<nome>/renders/`. Aprile **tutte e quattro** e confrontale con `description`, criteri e vincoli: forma, lato e numero di fori, parti mancanti o staccate. Poi registra ciò che hai visto:

```bash
uv run agent-3d review-renders <nome> --passed --reason "<che cosa si vede>"
```

Usa `--failed` con il motivo se qualcosa non corrisponde o non si capisce. Se non puoi aprire le immagini, non registrare un esito: di' al maker che il controllo non è eseguito.

## 5. Riferire

Mostra al maker, per ogni misura, valore atteso, tolleranza, valore misurato ed esito, poi solidità e render. Di' che la verifica è superata solo se `review-renders` lo dice; altrimenti elenca che cosa la blocca. Se è superata e il maker vuole i file, prosegui con la skill `export-part`. Dopo ogni modifica a specifiche o modello la verifica decade e va ripetuta dal punto 1.
