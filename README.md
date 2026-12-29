# agent-3d-designer

Un ambiente per gestire i propri progetti 3D con un agente AI. Descrivi il pezzo a parole: l'agente raccoglie le misure, lo modella in SolidCraft, lo verifica e lo esporta per la stampa 3D.

**[Guarda la vetrina dei pezzi stampati](https://toto-castaldi.github.io/agent-3d-designer/)**

## Stato

La v0.1.0 copre l'intero flusso, dalla descrizione a parole ai file per la stampa. Le novità di ogni versione sono in [CHANGELOG.md](CHANGELOG.md).

## Che cosa fa

- creare ed elencare i progetti 3D, uno per cartella in `projects/`;
- progettare in dialogo con l'agente, senza misure inventate;
- verificare il modello rispetto alle specifiche;
- esportare in STL, 3MF e STEP;
- pubblicare i pezzi stampati in una vetrina, con più foto e, per ogni corpo, modello 3D ruotabile e render.

Slicing, stampa, disegni 2D, assiemi complessi e un'interfaccia grafica propria non sono compresi.

## Prerequisiti

- Linux
- [uv](https://docs.astral.sh/uv/) e Python 3.12 (se manca, lo scarica uv)
- Claude Code o pi
- SolidCraft 0.73.0, la versione dichiarata dal progetto, o una più recente adottata dall'[aggiornamento automatico](#aggiornamento-automatico): si installa come descritto sotto
- [Blender](https://www.blender.org/download/), facoltativo: serve solo all'agente per creare foto sintetiche dei pezzi per la vetrina. Il comando `blender` deve essere nel `PATH`; provato con la 5.2.6 e la 5.3.1

## Preparazione

Per usare l'ambiente con i tuoi progetti segui la [guida per usare una propria copia](docs/guide.md): dalla creazione della copia al primo pezzo esportato, fino agli aggiornamenti. Le sezioni che seguono sono il riferimento dei comandi.

Da un clone del repository:

```bash
uv sync
```

Il comando crea l'ambiente in `.venv/` con le versioni bloccate in `uv.lock`. Per controllare che funzioni:

```bash
uv run pytest -m "not integration"   # test unitari
uv run pytest -m integration         # test di integrazione
```

### SolidCraft

Basta la riga di comando, che si installa nella home senza sudo:

```bash
V=0.73.0; B=https://github.com/tangency-labs/solidcraft/releases/download/v$V; O=~/.local/opt/solidcraft-$V
cd "$(mktemp -d)"
curl -fLO $B/solidcraft-cli-$V-linux-x86_64.tar.gz
curl -fLO $B/SHA256SUMS.txt && sha256sum --ignore-missing -c SHA256SUMS.txt
mkdir -p $O/cli ~/.local/bin
tar xzf solidcraft-cli-$V-linux-x86_64.tar.gz -C $O/cli --strip-components=1
ln -sfn $O/cli/solidcraft-cli ~/.local/bin/solidcraft-cli
```

`~/.local/bin` deve essere nel `PATH`. Dalla cartella del repository, controlla l'installazione:

```bash
uv run agent-3d check-cad
```

Il comando segnala se SolidCraft manca o ha una versione né dichiarata né adottata.

### Aggiornamento automatico

A ogni avvio di Claude Code o pi l'ambiente controlla in background se esistono versioni stabili più recenti; l'agente si può usare subito.

- **SolidCraft:** la nuova versione è scaricata a parte e provata con i test di integrazione, in una copia temporanea del repository. Se li supera diventa quella in uso, altrimenti resta la precedente. Se manca, è installata la versione dichiarata.
- **Blender:** se è installato da un archivio in una cartella `blender-X.Y.Z-linux-x64` scrivibile, la nuova versione è messa accanto. Il collegamento `blender`, nella stessa cartella che le contiene, punta sempre all'ultima: metti quello nel `PATH`, per esempio `~/programs/blender`.

Le versioni precedenti restano sul disco: ognuna occupa alcune centinaia di MB e puoi cancellarla a mano. L'esito compare all'avvio successivo; dopo un aggiornamento di SolidCraft riconnetti il server MCP `solidcraft`. Programmi installati in altri modi, per esempio con snap, non sono toccati.

```bash
uv run agent-3d update-tools             # controlla e aggiorna adesso
uv run agent-3d update-tools --retry     # riprova anche le versioni non adottate
uv run agent-3d update-tools --disable   # disattiva il controllo all'avvio; --enable lo riattiva
```

Il registro dell'ultimo controllo all'avvio è `~/.local/state/agent-3d-designer/updates.log`. Per tornare a una versione precedente di SolidCraft disattiva il controllo e fai puntare di nuovo `~/.local/bin/solidcraft-cli` alla sua cartella in `~/.local/opt/`.

## Creare un progetto 3D

Chiedilo all'agente a parole, per esempio «crea un progetto per una staffa da mensola», oppure usa il comando:

```bash
uv run agent-3d new staffa-mensola
```

Il comando crea `projects/staffa-mensola/` con le specifiche da compilare (`specs.toml`, in millimetri e gradi), le note (`notes.md`) e la cartella degli export. Il nome ammette solo lettere minuscole senza accenti, cifre e trattini.

## Elencare i progetti

```bash
uv run agent-3d list
```

Per ogni progetto mostra descrizione e stato: specifiche da completare, specifiche confermate, modello in lavorazione o modello verificato, con il motivo tra parentesi quando qualcosa è da fare. I progetti illeggibili sono segnalati in fondo.

## Raccogliere le specifiche

Descrivi il pezzo all'agente, per esempio «raccogli le specifiche di staffa-mensola: una staffa a L per una mensola da 20 cm». L'agente chiede le misure che mancano, propone eventuali assunzioni e scrive tutto in `projects/staffa-mensola/specs.toml`. Se il pezzo deve accoppiarsi a un oggetto, dai anche le misure dell'oggetto: restano registrate a parte, con la loro tolleranza, e ogni quota che ne deriva lo indica. Gli angoli sono in gradi. Quando approvi il riepilogo registra la tua conferma, che decade se le specifiche cambiano.

```bash
uv run agent-3d check-specs staffa-mensola     # che cosa manca, o se sono confermate
uv run agent-3d confirm-specs staffa-mensola   # registra la tua conferma
```

## Modellare e correggere

Scegli il progetto attivo e apri l'agente come descritto in [Uso con un agente](#uso-con-un-agente), poi chiedi per esempio «modella staffa-mensola». Servono specifiche confermate: altrimenti l'agente si ferma e lo segnala.

L'agente salva il modello in `projects/staffa-mensola/model.sc` e a ogni iterazione indica le immagini da aprire in `projects/staffa-mensola/renders/`. Correggi a parole, per esempio «fai la staffa larga 90 mm»: l'agente aggiorna le specifiche, ti chiede di confermarle e cambia il parametro del modello.

```bash
uv run agent-3d check-model staffa-mensola   # differenze tra parametri del modello e specifiche
uv run agent-3d render staffa-mensola        # rigenera le immagini del modello salvato
```

## Verificare

Chiedi all'agente «verifica staffa-mensola». L'agente indica in `projects/staffa-mensola/checks.toml` come misurare ogni criterio delle specifiche; il comando misura il modello con SolidCraft, controlla che sia un solido chiuso e scrive il rapporto in `projects/staffa-mensola/verification.toml`, con valore atteso, tolleranza, valore misurato ed esito. L'agente guarda poi i render e ne registra l'esito.

```bash
uv run agent-3d verify staffa-mensola
uv run agent-3d review-renders staffa-mensola --passed --reason "staffa a L con due fori sulla base"
```

La verifica è superata solo se lo sono tutti i controlli: uno non eseguito la blocca. Decade se cambiano le specifiche o il modello.

## Esportare

Chiedi all'agente «esporta staffa-mensola», oppure usa il comando:

```bash
uv run agent-3d export staffa-mensola
```

Crea in `projects/staffa-mensola/exports/` i file `staffa-mensola.stl`, `.3mf` e `.step`, in millimetri; se il modello ha più corpi, un file per corpo in ogni formato (`staffa-mensola-base.stl`). Serve una verifica valida e superata: altrimenti il comando rifiuta e dice il motivo. Prima di pubblicarli, rilegge i file e li confronta con il modello.

Aprendo il 3MF, Bambu Studio può mostrare l'avviso «The 3mf file has invalid config, load geometry data only»: il file contiene solo la geometria, senza impostazioni di stampa, e basta premere OK.

Gli export non sono in git: in un clone pulito si rigenerano con lo stesso comando.

## Vetrina dei pezzi stampati

I pezzi già stampati sono nella [vetrina](https://toto-castaldi.github.io/agent-3d-designer/), con descrizione, foto e, per ogni corpo, modello 3D da ruotare e ingrandire e render. Per aggiungerne o correggerne uno chiedi all'agente, da `main` senza modifiche in sospeso: «aggiungi staffa-mensola alla vetrina con la foto ~/foto/staffa.jpg». L'agente usa questi comandi:

```bash
uv run agent-3d showcase-publish staffa-mensola --photo ~/foto/staffa.jpg --photo ~/foto/retro.jpg --title "Staffa da mensola" --description "…"
uv run agent-3d showcase-build /tmp/vetrina   # facoltativo: genera il sito in locale
```

Il primo richiede un progetto con la verifica superata: riduce le foto, ne toglie i metadati, ricava dal sorgente modello 3D e render di ogni corpo, poi fa commit e push su `main`; il sito si aggiorna in qualche minuto. Se vuoi mostrare il pezzo in uso, chiedi all'agente una foto sintetica: la crea con Blender, se è installato, e la descrizione la dichiara come tale; almeno una foto vera della stampa serve comunque. Per attivare la vetrina in una propria copia vedi la [guida](docs/guide.md#6-vetrina-dei-pezzi-stampati-facoltativa).

## Uso con un agente

L'agente può scrivere con SolidCraft solo nella cartella del progetto attivo, che va scelto prima di aprirlo. Per una prova:

```bash
uv run agent-3d new prova
uv run agent-3d use prova
```

Poi apri l'agente dalla cartella del repository:

- **Claude Code:** `claude`, e approva il server MCP `solidcraft` quando lo chiede. `/mcp` ne mostra lo stato.
- **pi:** `pi --approve`, che considera attendibile la configurazione del repository.

Chiedi per esempio: «Con SolidCraft crea un cubo di 10 mm, misurane il volume e salvalo in `projects/prova/cubo.sc`». Il volume atteso è 1000 mm³.

Per cambiare progetto esegui di nuovo `uv run agent-3d use <nome>` e riconnetti il server MCP (in Claude Code da `/mcp`), oppure riapri l'agente. Se il server non parte, `uv run agent-3d mcp` mostra il motivo.

Facoltativo, per vedere in `git diff` le modifiche ai file `.sc` come testo:

```bash
git config diff.solidcraft.textconv "solidcraft-cli textconv"
```

## Licenza

Il materiale di questo repository è a uso libero non commerciale: puoi usarlo, modificarlo e condividerlo gratis, citando Toto Antonio Castaldi come autore.

- **Puoi**, per esempio, stampare un pezzo per te o per regalarlo, o adattarlo alle tue misure e condividere il risultato gratis.
- **Serve un accordo** se vuoi guadagnarci, per esempio vendendo i pezzi stampati o i file: [apri una issue](https://github.com/toto-castaldi/agent-3d-designer/issues/new) e ne parliamo.

Il codice ha licenza [PolyForm Noncommercial 1.0.0](LICENSES/PolyForm-Noncommercial-1.0.0.md); progetti 3D, immagini e documentazione [CC BY-NC 4.0](LICENSES/CC-BY-NC-4.0.txt). Il dettaglio per cartella e le esclusioni sono in [LICENSE.md](LICENSE.md).

## Documentazione

- [Guida per usare una propria copia](docs/guide.md)
- [Requisiti](docs/requirements/README.md)
- [Design tecnico](docs/design/README.md)
- [Changelog](CHANGELOG.md)
