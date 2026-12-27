# Showcase

La vetrina dei progetti stampati è un sito statico su GitHub Pages: una sola pagina con foto, titolo e descrizione.

## File

```text
showcase/<account>/<progetto>/
├── entry.toml   title e description
└── photo.jpg    foto preparata per il web
```

- `<account>` è il proprietario GitHub di `origin`, in minuscolo. Ogni copia scrive e pubblica solo la propria cartella: gli aggiornamenti dall'originale non vanno in conflitto e le voci altrui non compaiono nel sito.
- `<progetto>` è il nome in `projects/`: una sola voce per progetto, quindi nessun duplicato.
- La foto è un JPEG sRGB raddrizzato, con il lato maggiore di al massimo 1600 pixel e senza metadati. L'originale resta fuori dal repository.

## Pubblicazione

`agent-3d showcase-publish` rifiuta di lavorare fuori da `main`, con modifiche non salvate o con commit non pubblicati; se `main` è indietro lo avanza con fast-forward. Poi scrive la voce, crea un commit con i soli file della voce e ne fa il push su `origin`. Se fallisce prima del commit ripristina i file; se fallisce il push, il commit resta locale e l'errore lo dice. Senza differenze non crea commit.

Il workflow `.github/workflows/showcase.yml` parte quando su `main` cambiano le voci, il generatore o il workflow stesso. Esegue `agent-3d showcase-build` e pubblica il risultato; se l'account non ha voci termina senza pubblicare. La pagina generata non è in git.

L'origine di Pages è GitHub Actions e non una cartella del branch, perché pubblicare `docs/` metterebbe online anche requisiti e design.

La skill `update-showcase` cura testo e foto; la deroga al processo che le consente il push su `main` è in `AGENTS.md` §8.
