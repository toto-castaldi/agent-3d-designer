---
name: update-showcase
description: Aggiunge o aggiorna un progetto stampato nella vetrina pubblica su GitHub Pages, con foto, modelli 3D ruotabili, render e descrizione; può creare con Blender foto sintetiche del pezzo ambientato. Da usare quando l'utente fornisce la foto di un pezzo stampato, chiede un'immagine fotorealistica di un pezzo o del suo uso, o chiede di pubblicare, mostrare o correggere un progetto nella vetrina o nel sito.
---

# Aggiornare la vetrina

La vetrina è solo descrittiva: non servono item, branch o gate. Il comando lavora su `main` e fa da solo commit e push dei file del progetto in `showcase/`: è l'eccezione di `AGENTS.md` §8 e vale solo per quei file. Non scrivere a mano in `showcase/` e non fare commit o push di altro.

Ogni voce ha sempre tre sezioni: **Foto**, una o più; **Modello 3D** da ruotare e ingrandire nel browser e **Render**, uno per ogni corpo del pezzo. Tu fornisci le foto, anche sintetiche (punto 2); modelli e render li ricava il comando dal sorgente, a ogni pubblicazione. Non prepararli a mano e non pubblicare una voce incompleta.

## 1. Preparare

1. Individua il progetto in `projects/` e le foto, nell'ordine in cui mostrarle: la prima è anche la miniatura del pezzo e almeno una è una fotografia vera della stampa: una foto sintetica si aggiunge, non la sostituisce. Se l'ordine non è chiaro proponine uno. Se la voce non esiste ancora e manca la foto, chiedila: non cercarla tra i file personali del maker. Il progetto deve avere la verifica superata (`uv run agent-3d list`); se non lo è, passa prima dalla skill `verify-part`.
2. Guarda ogni foto. Se mostra persone riconoscibili, indirizzi, documenti o altri dati personali, o sembra di terzi (per esempio un'immagine di catalogo), avvisa il maker e aspetta la sua decisione. Metadati e posizione li toglie il comando.
3. Se il pezzo ha più corpi, il visitatore ne legge i nomi: controlla che nel modello siano parlanti (`Guscio davanti`, non `Body2`), altrimenti correggili con la skill `model-part` e ripeti la verifica.
4. Scrivi un titolo breve e una descrizione di poche frasi per chi non conosce il progetto: che cos'è, a che cosa serve, una o due scelte interessanti. Ricavala da `specs.toml` e dalla foto; non inventare misure, materiali o esiti. Se un'immagine è sintetica, dillo e indica quale («La prima immagine è un render del tavolo con i rialzi montati»). Se la voce esiste, parti da `showcase/<account>/<nome>/entry.toml` e cambia solo ciò che serve.
5. Mostra titolo, descrizione e ordine delle foto al maker. La sua richiesta di aggiornare la vetrina basta per pubblicare: chiedi conferma solo se hai un dubbio.

## 2. Foto sintetica con Blender, se serve

È un'immagine fotorealistica del pezzo in uso, per esempio montato sul suo oggetto. Falla quando il maker la chiede; puoi proporla, senza insistere, se le foto non fanno capire a che cosa serve il pezzo.

1. **Blender.** Controlla con `blender --version`. Se manca, dillo al maker e fermati qui: è facoltativo, lo installa lui; non scaricarlo né installarlo tu. Il resto della vetrina funziona senza.
2. **Riferimenti.** Il pezzo è lo STL di `projects/<nome>/exports/`, rigenerato con la skill `export-part`: non rimodellarlo e non deformarlo. L'oggetto si ricostruisce dalle foto del maker, dalle misure in `[object]` e da fonti trovate in rete; di' al maker che cosa hai stimato. Se non sai quanti pezzi si usano o come si montano, chiedilo. Le immagini di terzi servono solo da riferimento: non entrano nella scena né nella vetrina.
3. **Scena.** Scrivi uno script Python e lancialo senza finestra: `blender -b --python-exit-code 1 --python scena.py -- <argomenti>`. Lavora in una cartella temporanea fuori dal repository.
   - Lo STL è in millimetri e Blender lavora in metri: scala 0,001.
   - Usa Cycles, materiali procedurali e gli HDRI inclusi in Blender: niente da scaricare. Smussa gli spigoli dell'oggetto, varia le venature da un elemento all'altro, aggiungi un sole e poca profondità di campo.
   - Posiziona i contatti con le quote del pezzo: ciò che appoggia tocca, ciò che entra in una sede ha il suo gioco, niente si compenetra.
4. **Anteprime.** Provane di piccole e con pochi campioni, meno di un minuto l'una: una d'insieme e una ravvicinata su ogni punto in cui il pezzo tocca l'oggetto. Guardale, confrontale con le foto e correggi. Solo dopo lancia in background il render finale, con il lato lungo di circa 1500 pixel.
5. **Consegna.** Mostra l'immagine al maker, dicendo che è sintetica e che cosa è stimato. Non serve copiarla nel repository: indica il file a `--photo` come una foto qualsiasi e ricorda al maker di conservare l'originale, se lo vuole.

Non creare immagini che facciano passare per stampato o collaudato un pezzo che non lo è, e non aggiungere persone, marchi o luoghi riconoscibili.

## 3. Pubblicare

```bash
uv run agent-3d showcase-publish <nome> --photo <file> [--photo <file> …] --title "<titolo>" --description "<descrizione>"
```

Ripeti `--photo` per ogni foto, nell'ordine scelto: l'elenco sostituisce tutte le foto attuali, quindi per aggiungerne una indica anche le altre. Senza `--photo` restano quelle attuali. Modelli e render si rigenerano comunque, quindi ripeti il comando anche quando il modello di un pezzo già pubblicato cambia. Nel testo tra virgolette doppie anteponi `\` a `"`, `$` e accenti gravi.

## 4. Se è rifiutato

Se manca una verifica valida e superata, usa la skill `verify-part` e poi ripeti. Negli altri casi riferisci il motivo e non aggirarlo: non cambiare branch, non mettere da parte modifiche e non pubblicare altri commit senza che il maker lo chieda. Se il commit è rimasto locale perché il push non è riuscito, dillo e chiedi come procedere.

## 5. Riferire

Guarda i `render-N.jpg` nella cartella della voce: ognuno deve mostrare il corpo con quel numero in `bodies` di `entry.toml`. Controlla la pubblicazione con `gh run list --workflow showcase.yml --limit 1`, se `gh` è disponibile, e indica l'indirizzo del sito: `https://<account>.github.io/<repository>/`. Se il workflow fallisce perché Pages non è attivo, rimanda alla sezione sulla vetrina di `docs/guide.md`.
