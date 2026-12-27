---
name: update-showcase
description: Aggiunge o aggiorna un progetto stampato nella vetrina pubblica su GitHub Pages, con foto, render, modello 3D ruotabile e descrizione. Da usare quando l'utente fornisce la foto di un pezzo stampato, o chiede di pubblicare, mostrare o correggere un progetto nella vetrina o nel sito.
---

# Aggiornare la vetrina

La vetrina è solo descrittiva: non servono item, branch o gate. Il comando lavora su `main` e fa da solo commit e push dei file del progetto in `showcase/`: è l'eccezione di `AGENTS.md` §8 e vale solo per quei file. Non scrivere a mano in `showcase/` e non fare commit o push di altro.

Ogni voce mostra sempre **foto del pezzo stampato, render 3D e modello 3D** da ruotare e ingrandire nel browser. Tu fornisci la foto; render e modello li ricava il comando dal sorgente, a ogni pubblicazione. Non prepararli a mano e non pubblicare una voce incompleta.

## 1. Preparare

1. Individua il progetto in `projects/` e la foto della stampa. Se la voce non esiste ancora e manca la foto, chiedila: non cercarla tra i file personali del maker. Il progetto deve avere la verifica superata (`uv run agent-3d list`); se non lo è, passa prima dalla skill `verify-part`.
2. Guarda la foto. Se mostra persone riconoscibili, indirizzi, documenti o altri dati personali, avvisa il maker e aspetta la sua decisione. Metadati e posizione li toglie il comando.
3. Scrivi un titolo breve e una descrizione di poche frasi per chi non conosce il progetto: che cos'è, a che cosa serve, una o due scelte interessanti. Ricavala da `specs.toml` e dalla foto; non inventare misure, materiali o esiti. Se la voce esiste, parti da `showcase/<account>/<nome>/entry.toml` e cambia solo ciò che serve.
4. Mostra titolo e descrizione al maker. La sua richiesta di aggiornare la vetrina basta per pubblicare: chiedi conferma solo se hai un dubbio.

## 2. Pubblicare

```bash
uv run agent-3d showcase-publish <nome> --photo <file> --title "<titolo>" --description "<descrizione>"
```

Senza `--photo` resta la foto attuale; render e modello 3D si rigenerano comunque, quindi ripeti il comando anche quando il modello di un pezzo già pubblicato cambia. Nel testo tra virgolette doppie anteponi `\` a `"`, `$` e accenti gravi.

## 3. Se è rifiutato

Se manca una verifica valida e superata, usa la skill `verify-part` e poi ripeti. Negli altri casi riferisci il motivo e non aggirarlo: non cambiare branch, non mettere da parte modifiche e non pubblicare altri commit senza che il maker lo chieda. Se il commit è rimasto locale perché il push non è riuscito, dillo e chiedi come procedere.

## 4. Riferire

Guarda `render.jpg` nella cartella della voce: deve mostrare il pezzo della foto. Controlla la pubblicazione con `gh run list --workflow showcase.yml --limit 1`, se `gh` è disponibile, e indica l'indirizzo del sito: `https://<account>.github.io/<repository>/`. Se il workflow fallisce perché Pages non è attivo, rimanda alla sezione sulla vetrina di `docs/guide.md`.
