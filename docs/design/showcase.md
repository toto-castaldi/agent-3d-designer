# Showcase

La vetrina dei progetti stampati è un sito statico su GitHub Pages: una sola pagina che per ogni pezzo mostra titolo, descrizione, foto, render e modello 3D ruotabile.

## File

```text
showcase/<account>/<progetto>/
├── entry.toml   title e description
├── photo.jpg    foto preparata per il web
├── render.jpg   render isometrico preparato per il web
└── model.glb    modello 3D per il browser, con tutti i corpi
```

- `<account>` è il proprietario GitHub di `origin`, in minuscolo. Ogni copia scrive e pubblica solo la propria cartella: gli aggiornamenti dall'originale non vanno in conflitto e le voci altrui non compaiono nel sito.
- `<progetto>` è il nome in `projects/`: una sola voce per progetto, quindi nessun duplicato.
- La foto è un JPEG sRGB raddrizzato, con il lato maggiore di al massimo 1600 pixel e senza metadati. L'originale resta fuori dal repository.

- `render.jpg` e `model.glb` nascono da `model.sc` a ogni pubblicazione, solo se la verifica è valida e superata; non si preparano né si modificano a mano. Sono versionati perché GitHub Actions non ha SolidCraft.
- Il GLB lo scrive SolidCraft con la sua precisione predefinita: pesa pochi kilobyte e serve solo a guardare il pezzo. Non è un export per la stampa e non sta in `exports/`.
- Tutti e quattro i file sono obbligatori: se ne manca uno `showcase-build` si ferma e dice di ripubblicare la voce.

## Modello 3D nel browser

La pagina usa il componente [`model-viewer`](https://modelviewer.dev/) 4.4.0 (licenza Apache 2.0), copiato senza modifiche, salvo il riferimento alla source map, in `src/agent_3d_designer/assets/` e servito dal sito stesso: niente CDN e niente librerie da compilare. Gestisce rotazione e ingrandimento con mouse, dita e tastiera. Per aggiornarlo si sostituiscono `model-viewer.min.js` e la licenza con quelli del pacchetto npm `@google/model-viewer`. Il componente scaricherebbe decodificatori esterni solo per modelli compressi, che SolidCraft non produce.

La pagina contiene tutti i pezzi ma ne mostra uno solo: quello indicato da `#<progetto>` nell'indirizzo, altrimenti uno scelto a caso a ogni caricamento. Il selettore è una fila di collegamenti `#<progetto>` con titolo e miniatura, che `showcase-build` ricava dalla foto; con un solo pezzo non compare. Le immagini dei pezzi nascosti non si scaricano.

Le tre viste stanno in un carosello: un solo riquadro, con pulsanti per nome e frecce. Foto e render si scorrono anche con il dito; sul modello 3D il dito lo ruota, quindi si cambia vista con i pulsanti. Il modello si scarica quando diventa visibile.

Senza JavaScript la pagina elenca tutti i pezzi e il selettore porta a quello scelto; i pulsanti del carosello non compaiono, ma il riquadro si scorre lo stesso e mostra foto e render.

## Pubblicazione

`agent-3d showcase-publish` rifiuta di lavorare fuori da `main`, con modifiche non salvate o con commit non pubblicati; se `main` è indietro lo avanza con fast-forward. Poi ricava render e modello 3D, scrive la voce, crea un commit con i soli file della voce e ne fa il push su `origin`. Se fallisce prima del commit ripristina i file; se fallisce il push, il commit resta locale e l'errore lo dice. Senza differenze non crea commit.

Il workflow `.github/workflows/showcase.yml` parte quando su `main` cambiano le voci, il generatore o il workflow stesso. Esegue `agent-3d showcase-build` e pubblica il risultato; se l'account non ha voci termina senza pubblicare. La pagina generata non è in git.

L'origine di Pages è GitHub Actions e non una cartella del branch, perché pubblicare `docs/` metterebbe online anche requisiti e design.

La skill `update-showcase` cura testo e foto; la deroga al processo che le consente il push su `main` è in `AGENTS.md` §8.
