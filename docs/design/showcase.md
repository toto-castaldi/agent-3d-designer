# Showcase

La vetrina dei progetti stampati è un sito statico su GitHub Pages: una sola pagina con il catalogo dei pezzi e, per ognuno, una scheda con titolo, descrizione e tre sezioni: foto, modelli 3D ruotabili e render.

## File

```text
showcase/<account>/<progetto>/
├── entry.toml     title, description, photos (quante) e bodies (nomi dei corpi)
├── photo-N.jpg    foto preparate per il web, nell'ordine scelto dal maker
├── model-N.glb    modello 3D per il browser del corpo N
└── render-N.jpg   render isometrico del corpo N, preparato per il web
```

- `<account>` è il proprietario GitHub di `origin`, in minuscolo. Ogni copia scrive e pubblica solo la propria cartella: gli aggiornamenti dall'originale non vanno in conflitto e le voci altrui non compaiono nel sito.
- `<progetto>` è il nome in `projects/`: una sola voce per progetto, quindi nessun duplicato.
- `N` parte da 1. I corpi seguono l'ordine del sorgente e il loro nome in SolidCraft è quello che legge il visitatore; con un solo corpo non compare.
- Le foto sono JPEG sRGB raddrizzati, con il lato maggiore di al massimo 1600 pixel e senza metadati. Gli originali restano fuori dal repository.
- Modelli e render nascono da `model.sc` a ogni pubblicazione, solo se la verifica è valida e superata; non si preparano né si modificano a mano. Sono versionati perché GitHub Actions non ha SolidCraft.
- SolidCraft esporta in GLB un corpo alla volta; il render, che disegna sempre tutti i corpi del file, parte da uno STEP temporaneo con quel solo corpo.
- Il GLB lo scrive SolidCraft con la sua precisione predefinita: pesa pochi kilobyte e serve solo a guardare il pezzo. Non è un export per la stampa e non sta in `exports/`.
- `entry.toml` dice quali file servono: se ne manca uno, o se la voce non indica foto e corpi, `showcase-build` si ferma e dice di ripubblicarla. La ripubblicazione toglie i file non più usati e, senza nuove foto, conserva quelle presenti, compresa `photo.jpg` delle voci con una sola foto senza numero.

## Foto sintetiche

Una foto può essere un'immagine fotorealistica preparata dall'agente con Blender, senza finestra e con uno script Python scritto per quel pezzo. Per la vetrina è una foto come le altre: passa da `--photo`, e il sito non la distingue. Lo dice la descrizione, che indica quale immagine è sintetica; almeno una foto resta una fotografia vera della stampa. Né `showcase-publish` né `showcase-build` controllano questi due punti: se ne occupa la skill.

Il pezzo viene dagli STL di `exports/`, quindi dal modello verificato; l'oggetto su cui è montato è ricostruito da foto e misure e può contenere stime. Script, scena e immagine a piena risoluzione restano fuori dal repository. Blender non è una dipendenza del pacchetto: nessun comando `agent-3d` lo usa e il workflow non ne ha bisogno.

## Modello 3D nel browser

La pagina usa il componente [`model-viewer`](https://modelviewer.dev/) 4.4.0 (licenza Apache 2.0), copiato senza modifiche, salvo il riferimento alla source map, in `src/agent_3d_designer/assets/` e servito dal sito stesso: niente CDN e niente librerie da compilare. Gestisce rotazione e ingrandimento con mouse, dita e tastiera. Per aggiornarlo si sostituiscono `model-viewer.min.js` e la licenza con quelli del pacchetto npm `@google/model-viewer`. Il componente scaricherebbe decodificatori esterni solo per modelli compressi, che SolidCraft non produce.

La pagina contiene il catalogo e tutte le schede, ma mostra una cosa sola: la scheda indicata da `#<progetto>` nell'indirizzo, altrimenti il catalogo. Quello che è nascosto non si scarica.

- **Catalogo:** griglia di collegamenti `#<progetto>` in ordine alfabetico, con titolo e miniatura quadrata; due colonne su telefono, quante ne entrano sugli schermi più larghi. `showcase-build` ricava la miniatura dalla prima foto, con il lato maggiore di al massimo 480 pixel perché resti nitida sugli schermi ad alta densità; si scarica quando sta per diventare visibile.
- **Scheda:** in alto ha i collegamenti a tutti i pezzi (`#`), al precedente e al successivo, in cerchio. Si apre sempre dall'inizio.
- **Posizione:** lo script salva in `sessionStorage` il punto del catalogo da cui si parte e lo ripristina al ritorno, anche dopo aver aperto una foto a tutta pagina.
- **Un solo pezzo:** si vede la sua scheda, senza catalogo né collegamenti ad altri pezzi.

Le tre sezioni occupano lo stesso riquadro e si cambia dall'una all'altra solo con i pulsanti che ne portano il nome. Ogni sezione scorre i propri elementi con le frecce ai suoi lati, che compaiono con almeno due elementi insieme a nome del corpo e posizione; dopo l'ultimo si torna al primo. Foto e render si scorrono anche con il dito; sul modello 3D il dito lo ruota, quindi si usano le frecce. I modelli si scaricano quando diventano visibili.

Senza JavaScript il catalogo sta in cima e i suoi collegamenti portano alle schede, elencate sotto; pulsanti e frecce non compaiono, le sezioni stanno una sotto l'altra e si scorrono lo stesso; si vedono foto e render.

## Nota di licenza

A fondo pagina, sotto il catalogo e sotto ogni scheda, il sito dell'account originale mostra autore, licenza CC BY-NC 4.0 e collegamento alle issue per gli accordi commerciali. L'account è la costante `ORIGINAL_OWNER` del generatore, confrontata con quello per cui si genera il sito: la vetrina di un altro maker non mostra la nota, quindi non attribuisce i suoi pezzi all'autore originale. Le condizioni complete sono in `LICENSE.md`.

## Pubblicazione

`agent-3d showcase-publish` rifiuta di lavorare fuori da `main`, con modifiche non salvate o con commit non pubblicati; se `main` è indietro lo avanza con fast-forward. Poi ricava render e modello 3D, scrive la voce, crea un commit con i soli file della voce e ne fa il push su `origin`. Se fallisce prima del commit ripristina i file; se fallisce il push, il commit resta locale e l'errore lo dice. Senza differenze non crea commit.

Il workflow `.github/workflows/showcase.yml` parte quando su `main` cambiano le voci, il generatore o il workflow stesso. Esegue `agent-3d showcase-build` e pubblica il risultato; se l'account non ha voci termina senza pubblicare. La pagina generata non è in git.

L'origine di Pages è GitHub Actions e non una cartella del branch, perché pubblicare `docs/` metterebbe online anche requisiti e design.

La skill `update-showcase` cura testo e foto; la deroga al processo che le consente il push su `main` è in `AGENTS.md` §8.
