# Guida: usare una propria copia

Questa guida porta da zero al primo pezzo esportato, in una copia dell'ambiente che è solo tua e che può ricevere gli aggiornamenti degli strumenti. Il riferimento di tutti i comandi è il [README](../README.md).

La copia è un normale repository git con due remote:

- `origin`: il **tuo** repository, anche privato, dove salvi i tuoi progetti;
- `upstream`: il repository originale, da cui ricevi soltanto gli aggiornamenti.

## 1. Prerequisiti

- Linux, con `git` e `curl`. Git deve conoscere nome ed email con cui firmare i salvataggi (`git config --global user.name "…"` e `user.email "…"`).
- [uv](https://docs.astral.sh/uv/getting-started/installation/): se manca Python 3.12, lo scarica uv.
- Un agente già configurato: Claude Code o pi.
- Un account su un servizio git, per esempio GitHub, con l'accesso da riga di comando funzionante.

SolidCraft si installa al punto 3. [Blender](https://www.blender.org/download/) è facoltativo: serve solo per le foto sintetiche della vetrina (punto 6).

## 2. Creare la propria copia

1. Sul tuo servizio git crea un repository **vuoto**, senza README, licenza o `.gitignore`. Può essere privato.
2. Clona l'originale chiamandolo `upstream` e pubblica la copia sul tuo repository, mettendo il suo indirizzo al posto di quello di esempio:

   ```bash
   git clone -o upstream https://github.com/toto-castaldi/agent-3d-designer.git mio-agent-3d
   cd mio-agent-3d
   git remote add origin git@github.com:TUO-NOME/mio-agent-3d.git
   git push -u origin main
   ```

3. Controlla con `git remote -v`: `origin` deve essere il tuo repository, `upstream` l'originale.

## 3. Installare

1. Installa SolidCraft con i comandi della sezione [SolidCraft](../README.md#solidcraft) del README, poi torna nella cartella `mio-agent-3d`.
2. Prepara gli strumenti e controlla l'installazione:

   ```bash
   uv sync
   uv run agent-3d check-cad
   ```

Se `check-cad` segnala che SolidCraft manca o ha un'altra versione, risolvi prima di proseguire. Da qui in poi SolidCraft e Blender si aggiornano da soli all'avvio dell'agente: vedi [Aggiornamento automatico](../README.md#aggiornamento-automatico) nel README, anche per disattivarlo.

## 4. Il primo progetto

L'esempio è una piastra di 60 × 40 × 4 mm con un foro al centro. Tutti i comandi si eseguono dalla cartella `mio-agent-3d`.

1. **Crea il progetto e rendilo attivo**, prima di aprire l'agente:

   ```bash
   uv run agent-3d new mia-piastra
   uv run agent-3d use mia-piastra
   ```

   Inizia i nomi dei tuoi progetti con un prefisso tuo, come `mia-` o le tue iniziali: così non coincidono con quelli degli esempi che potrebbero arrivare con un aggiornamento.

2. **Apri l'agente** con `claude`, approvando il server MCP `solidcraft` quando lo chiede, oppure con `pi --approve`.

3. **Descrivi il pezzo:**

   > Raccogli le specifiche di mia-piastra: una piastra rettangolare di prova, larga 60 mm, profonda 40 mm e spessa 4 mm, con un foro passante da 5 mm al centro. Tolleranza 0,2 mm su tutte le misure. Nessun vincolo di stampa.

   L'agente chiede ciò che manca, poi mostra il riepilogo. Controllalo e conferma.

4. **Fai modellare:** «modella mia-piastra». Apri le immagini che l'agente indica in `projects/mia-piastra/renders/` e, se serve, correggi a parole.

5. **Fai verificare:** «verifica mia-piastra». L'agente confronta ogni misura del modello con le specifiche.

6. **Fai esportare:** «esporta mia-piastra». In `projects/mia-piastra/exports/` trovi `mia-piastra.stl`, `mia-piastra.3mf` e `mia-piastra.step`, in millimetri: STL o 3MF per lo slicer, STEP per un altro CAD.

7. **Salva nella tua copia:**

   ```bash
   git add projects/mia-piastra
   git commit -m "Aggiunge mia-piastra"
   git push
   ```

   Render ed export non finiscono in git: si rigenerano con `uv run agent-3d render mia-piastra` e `uv run agent-3d export mia-piastra`.

In ogni momento `uv run agent-3d list` mostra a che punto è ogni progetto. Per passare a un altro, esegui `use` con il suo nome e riapri l'agente.

## 5. Progetti di esempio

Il repository originale può contenere progetti di esempio in `projects/`, accanto ai tuoi. Per vedere quali sono:

```bash
git fetch upstream
git ls-tree --name-only upstream/main projects/
```

Se il comando non stampa nulla, non ce ne sono.

- **Tenerli:** non devi fare nulla, si aggiornano insieme agli strumenti. Non modificarli: per partire da un esempio, copialo con un nome tuo e lavora sulla copia.

  ```bash
  cp -r projects/NOME-ESEMPIO projects/mio-NOME-ESEMPIO
  rm -f projects/mio-NOME-ESEMPIO/exports/*.*
  ```

- **Rimuoverli:** nascondili dalla tua cartella, senza cancellarli con git. Una cancellazione salvata con un commit andrebbe in conflitto al primo aggiornamento dell'esempio.

  ```bash
  git sparse-checkout set --no-cone '/*' '!/projects/NOME-ESEMPIO/'   # il primo
  git sparse-checkout add '!/projects/ALTRO-ESEMPIO/'                 # gli eventuali altri
  ```

  L'esempio sparisce da `projects/` e da `agent-3d list`, e gli aggiornamenti non lo fanno ricomparire. Se restano file generati, come render ed export, elimina la cartella a mano. Non riusare il nome di un esempio nascosto per un tuo progetto. `git sparse-checkout disable` fa ricomparire tutti gli esempi.

## 6. Vetrina dei pezzi stampati (facoltativa)

Se la tua copia è su GitHub, puoi pubblicare un sito con foto, render, modello 3D ruotabile e descrizione dei pezzi che hai stampato. Il sito è **pubblico**, e GitHub Pages su un repository privato richiede un piano a pagamento. Attivalo una volta sola:

1. nel tuo repository apri **Settings → Pages** e in **Source** scegli **GitHub Actions**;
2. nella scheda **Actions**, se richiesto, abilita i workflow.

Poi, da `main` senza modifiche in sospeso, chiedi all'agente: «aggiungi mia-piastra alla vetrina con la foto ~/foto/piastra.jpg». L'agente fa commit e push sul tuo `origin`; il sito è su `https://TUO-NOME.github.io/mio-agent-3d/`. Le foto sono ridotte e private dei metadati, posizione compresa. Puoi indicare più foto, nell'ordine in cui mostrarle; almeno una deve essere una fotografia vera della stampa. Con Blender installato puoi anche chiedere una foto sintetica del pezzo in uso, per esempio montato sul suo oggetto. Modelli 3D e render, uno per ogni corpo, sono ricavati dal progetto, che deve avere la verifica superata: anche la geometria del pezzo diventa pubblica.

Se un aggiornamento dell'ambiente aggiunge contenuti alla vetrina, il workflow può chiedere di ripubblicare le voci già presenti: chiedi all'agente di aggiornarle, le foto restano quelle.

Il sito mostra solo i progetti in `showcase/<tuo account>/`: le voci del repository originale non vi compaiono, e finché non ne aggiungi una tua non viene pubblicato nulla.

## 7. Ricevere gli aggiornamenti

1. Chiudi l'agente e salva il tuo lavoro con un commit: `git status` non deve elencare modifiche.
2. Scarica e unisci gli aggiornamenti:

   ```bash
   git fetch upstream
   git merge --no-edit upstream/main
   ```

3. Riallinea gli strumenti, controlla e salva nella tua copia:

   ```bash
   uv sync
   uv run agent-3d check-cad
   uv run agent-3d list
   git push
   ```

   Se `check-cad` chiede un'altra versione di SolidCraft, ripeti l'installazione del punto 3 con il README aggiornato.

Le novità sono nel [changelog](../CHANGELOG.md).

### Perché i tuoi progetti non creano conflitti

Gli aggiornamenti cambiano gli strumenti e gli esempi; i tuoi file stanno solo nelle cartelle dei tuoi progetti e delle tue voci della vetrina. Finché resta così, git unisce le due parti da solo. Quindi:

- lavora solo in `projects/<tuo-progetto>/`, con nomi che iniziano con il tuo prefisso, e lascia che sia `showcase-publish` a scrivere in `showcase/`;
- non modificare gli strumenti (`src/`, `.agents/`, `docs/`, `README.md`, i file di configurazione) né gli esempi.

Se git segnala comunque un conflitto, `git merge --abort` riporta tutto a prima dell'aggiornamento. `git diff --stat upstream/main...HEAD` elenca i file cambiati nella tua copia: quelli fuori dai tuoi progetti sono la causa.

## Licenza

- **Strumenti ed esempi** del repository originale sono a uso libero non commerciale: puoi usarli, modificarli e condividerli gratis citando l'autore, e lasciando al loro posto `LICENSE.md` e `LICENSES/`. Se vuoi guadagnarci serve un accordo, da chiedere con una [issue](https://github.com/toto-castaldi/agent-3d-designer/issues/new). Le condizioni complete sono in [LICENSE.md](../LICENSE.md).
- **I tuoi progetti restano tuoi**, con le loro foto e le loro voci della vetrina: decidi tu come farli usare. Fa eccezione un progetto ricavato da un esempio, che ne conserva le condizioni.

La tua vetrina non mostra una licenza. Se vuoi indicarne una, scrivila nella descrizione dei pezzi.

## Usare la copia su un altro computer

Clona il tuo repository, ricollega l'originale e ripeti l'installazione del punto 3:

```bash
git clone git@github.com:TUO-NOME/mio-agent-3d.git
cd mio-agent-3d
git remote add upstream https://github.com/toto-castaldi/agent-3d-designer.git
```

Il progetto attivo e gli esempi nascosti valgono per il singolo computer: vanno impostati di nuovo.
