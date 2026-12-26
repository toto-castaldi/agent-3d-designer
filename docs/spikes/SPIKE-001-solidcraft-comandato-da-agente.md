# SPIKE-001 — SolidCraft comandato da agente

- **Date:** 2026-12-26
- **Outcome:** Positive — SolidCraft 0.73.0 si adotta: Claude Code e pi hanno creato, misurato, modificato ed esportato lo stesso pezzo senza finestra. La verifica rispetto alle specifiche resta a carico degli script del progetto.
- **Requirements:** REQ-DES-002, REQ-VER-001, REQ-EXP-001, REQ-NFR-001, REQ-NFR-002, REQ-NFR-003, REQ-NFR-004

Prove su Ubuntu 24.04 x86_64 con SolidCraft 0.73.0, Claude Code 2.1.358 e pi 1.11.0. Dove un'affermazione viene solo dalla documentazione è indicato.

## Questions

1. Come si installano SolidCraft e la sua CLI su Linux e come se ne fissa la versione?
2. Claude Code e pi possono comandarlo, e come?
3. Che cosa funziona senza finestra e che cosa richiede l'applicazione aperta?
4. Il file `.sc` è testuale e confrontabile in git? Come espone i parametri?
5. Quali misure, controlli di solidità e render sono automatici?
6. Gli export STL, 3MF e STEP sono riproducibili, e in quali unità?
7. Come si limita l'accesso ai file alla cartella del progetto?
8. Un agente completa un pezzo parametrico di prova? Si adotta SolidCraft?

## Findings

### 1. Installazione e versione

Gli archivi `.tar.gz` delle release GitHub si installano nella home senza sudo. La sola CLI basta per lavorare senza finestra; l'applicazione è un secondo archivio. Insieme occupano 1,1 GB su disco.

```bash
V=0.73.0; B=https://github.com/tangency-labs/solidcraft/releases/download/v$V; O=~/.local/opt/solidcraft-$V
# in una cartella temporanea vuota
curl -fLO $B/solidcraft-cli-$V-linux-x86_64.tar.gz
curl -fLO $B/solidcraft-$V-linux-x86_64.tar.gz      # applicazione, facoltativa
curl -fLO $B/SHA256SUMS.txt && sha256sum --ignore-missing -c SHA256SUMS.txt
mkdir -p $O/cli $O/app
tar xzf solidcraft-cli-$V-linux-x86_64.tar.gz -C $O/cli --strip-components=1
tar xzf solidcraft-$V-linux-x86_64.tar.gz -C $O/app --strip-components=1
ln -s $O/cli/solidcraft-cli ~/.local/bin/solidcraft-cli
ln -s $O/app/bin/solidcraft ~/.local/bin/solidcraft
```

- La versione si fissa con il numero nell'URL e nella cartella; gli URL `latest` non vanno usati. Si controlla con `solidcraft-cli --version` (`solidcraft-cli 0.73.0`) o con `serverInfo.version` nell'inizializzazione MCP.
- SHA-256 della CLI linux-x86_64: `7ac0b38256450bc4579180b43885e1dad7d8a4d64adb0f0e459bbb84c2e9e168`.
- Alternativa non provata: il pacchetto PyPI `solidcraft`, presente anche in versione 0.73.0 (`uvx solidcraft@0.73.0 mcp`). AppImage, `.deb`, `.rpm`, Flatpak e Snap esistono ma non sono stati provati.

### 2. Comando da Claude Code e da pi

Entrambi usano lo stesso server MCP su stdio, `solidcraft-cli mcp --headless`, senza estensioni da scrivere.

| Agente | Configurazione provata | Esito |
| --- | --- | --- |
| Claude Code | file JSON con `mcpServers`, passato con `--mcp-config … --strict-mcp-config` | prova completata in 33 s |
| pi | `.pi/mcp.json` nella cartella, creato con `pi mcp add solidcraft -l --exposure direct -- …`, avvio con `--approve` | prova completata in 28 s |

- Il server elenca 11 strumenti: fra questi `call_command`, `batch`, `run_script`, `measure`, `inspect_design`, `screenshot` e `skill_reference`, che contiene le guide di modellazione della versione installata. `call_command` raggiunge i 1247 comandi del registro.
- `.pi/mcp.json` è oggi ignorato da git (`.gitignore` ammette solo `.pi/extensions/`): per versionarlo serve un'eccezione.
- La CLI (`run`, `eval`, `exec`, `snapshot`) fa le stesse operazioni da script, con codici di uscita: è la via per gli script Python.
- Non provati: un `.mcp.json` alla radice con la conferma interattiva di Claude Code, e la modalità `codemode` predefinita di pi.

### 3. Senza finestra e con l'applicazione aperta

Con `DISPLAY` e `WAYLAND_DISPLAY` rimossi hanno funzionato: creazione, modifica dei parametri, misure, analisi, salvataggio, export, immagini (`snapshot`, `render`). `snapshot` usa la GPU se c'è; con `SOLIDCRAFT_GPU=cpu` funziona lo stesso, ma non disegna i colori delle analisi.

L'applicazione aperta serve per vedere il modello mentre l'agente lavora, per catturare la finestra e per usare la selezione dell'utente (quest'ultima da documentazione). Provato: `solidcraft --control 7878` ascolta solo su `127.0.0.1`, protetto da token, e `solidcraft-cli mcp --connect 127.0.0.1:7878` ha creato un solido, catturato la finestra e salvato.

Senza display l'applicazione segnala l'errore ma non termina: negli script si usa solo la CLI. Senza `--headless`, `mcp` si collega da solo a un'applicazione aperta che lo consente (da documentazione): l'opzione va sempre indicata.

### 4. Formato `.sc`, git e parametri

`.sc` è un archivio ZIP, quindi per git è binario. Contiene `document.json` (storia delle feature e parametri) e una cache del modello. Si confronta come testo con `solidcraft-cli textconv`:

```bash
echo '*.sc diff=solidcraft' >> .gitattributes                          # versionato
git config diff.solidcraft.textconv "solidcraft-cli textconv"          # una volta per clone
```

Provato: cambiando `L`, `git diff` mostra solo la riga `"expr": "60 mm"` → `"expr": "80"`. Senza la configurazione locale git segnala soltanto file binari diversi. Il merge resta binario.

SolidCraft salva anche in `.json`, testo puro senza cache: ricostruito da lì, il pezzo ha dato export identici. Resta un'alternativa se servissero diff senza configurazione.

I parametri sono nomi con espressione e unità (`parameters.add`, `parameters.list`, `parameters.change`); feature, posizioni e altri parametri li usano per nome (`"L/2-bordo"`). `run --in x.sc --param L=80` ricostruisce con un altro valore senza toccare il sorgente. Un numero scritto in chiaro non segue i parametri: chi modella deve usare espressioni.

Risalvare sullo stesso nome lascia un `.sc.bak`; l'applicazione aperta crea un file `.~nome.sc.lock`. Entrambi vanno ignorati da git.

### 5. Misure, solidità e render

| Dato | Comando | Prova |
| --- | --- | --- |
| Volume, area, ingombro, baricentro, massa, numero di facce | `eval`, `measure` | volume della piastra 18519,3805 mm³, uguale al calcolo analitico |
| Solido chiuso | `closed` in `eval` | `true` sui solidi, `false` con volume `null` su una superficie aperta |
| Fori: diametro, profondità, centro, passante | `inspect.holes` | 4 fori Ø4,5 passanti nelle posizioni attese |
| Spessore minimo | `inspect.thickness` | pareti sotto la soglia elencate con il punto |
| Sbalzi per la stampa | `inspect.overhang.report` | eseguito, nessuno sbalzo sulla piastra |
| Interferenze fra corpi | `inspect.interference` | eseguito solo con un corpo: segnala che non c'era nulla da controllare |
| Immagini PNG | `snapshot`, `render`, `screenshot` | viste isometrica e dall'alto |

**Un'operazione riuscita non garantisce un pezzo corretto.** Due casi osservati, entrambi con codice di uscita 0 ed export scritto:

- con `bordo=1` i fori sono finiti a cavallo degli spigoli: `closed` è rimasto `true`. L'errore si vede perché `inspect.holes` non trova più fori e `inspect.thickness` segnala 0,86 mm;
- una superficie aperta è stata esportata in STL: l'errore si vede da `closed: false`.

Con una quota impossibile (`H=0`) o un parametro errato la CLI invece esce con 1 e non scrive nulla.

### 6. Riproducibilità e unità degli export

A parità di versione, sorgente e **nome del file**, due export in cartelle diverse sono risultati identici byte per byte per STL, 3MF e STEP, anche ricostruendo il modello senza cache. Claude Code e pi, partendo dalla stessa richiesta, hanno prodotto export identici fra loro.

- Con un nome diverso STEP e STL cambiano, perché lo contengono; il 3MF no. Il nome degli export deve quindi essere fisso.
- Non provata la stabilità fra versioni o computer diversi: il confronto richiesto da REQ-NFR-004 resta su dimensioni e volume.
- STEP dichiara millimetri (`SI_UNIT(.MILLI.,.METRE.)`), 3MF `unit="millimeter"`. STL non ha unità: le coordinate sono in millimetri.
- Un lettore indipendente di STL e 3MF ha trovato ingombri esatti, nessuno spigolo aperto e un volume maggiore dello 0,005% (piastra, qualità `standard`), dovuto alla triangolazione. Il volume dello STEP riletto con SolidCraft coincide.

### 7. Accesso ai file

`solidcraft-cli mcp --headless --allow-path <cartella progetto> --require-allow-path` limita il server a quella cartella, oltre a una cartella temporanea propria e a quella di recupero in `~/.local/share/solidcraft`. Provato: salvataggio ed export interni riusciti; rifiutati percorso esterno, `..`, link simbolico verso l'esterno, home, apertura di un file esterno. Il limite vale anche con `--connect`. Entrambi gli agenti hanno ricevuto il rifiuto.

- Il percorso può essere relativo alla cartella di avvio (`projects/demo`): la configurazione si può versionare senza percorsi assoluti.
- La cartella deve esistere all'avvio, altrimenti con `--require-allow-path` il server non parte. Il progetto attivo è quindi fissato all'avvio; cambiarlo richiede di riavviare il server.
- **Il limite vale solo per il server MCP.** La CLI diretta (`run`, `exec`) scrive ovunque l'utente possa scrivere, e un agente con una shell può usarla. Gli script devono controllare i percorsi da soli.
- Un isolamento con `bwrap` non è utilizzabile qui: Ubuntu 24.04 blocca gli user namespace non privilegiati (`kernel.apparmor_restrict_unprivileged_userns = 1`) e cambiarlo richiede sudo.

### 8. Pezzo di prova e conclusione

Staffa a L parametrica (larghezza 50, profondità 30, altezza 40, spessore 4, foro 5 mm), chiesta a parole ai due agenti con i soli strumenti MCP.

| Passo | Atteso | Claude Code | pi |
| --- | --- | --- | --- |
| Volume con spessore 4 | 13042,92 mm³ | 13042,92 | 13042,92 |
| Volume con spessore 5 | 16053,65 mm³ | 16053,65 | 16053,65 |
| Ingombro | 50 × 30 × 40 mm | uguale | uguale |
| STL, 3MF, STEP, immagine | prodotti | sì | sì |
| Export fuori cartella | rifiutato | rifiutato | rifiutato |

I volumi sono stati ricalcolati a parte dai file salvati. Cambiando poi `larghezza` e `altezza` da CLI, entrambi i sorgenti si sono ricostruiti con l'ingombro atteso.

**Conclusione: si adotta SolidCraft**, versione 0.73.0, comandato via MCP dagli agenti e via CLI dagli script. Non emergono motivi per provare un'alternativa.

## Limits, costs and risks

- Progetto giovane: repository creato il 2026-10-07, con le versioni 0.71.0, 0.72.0, 0.72.1 e 0.73.0 uscite fra il 24 e il 26 dicembre 2026. Secondo le note di rilascio, versioni vecchie possono non aprire file più recenti. La versione va fissata e aggiornata di proposito, ripetendo i test di integrazione.
- Licenza MIT oppure Apache-2.0; nessun costo né account per l'uso locale.
- La prova di Claude Code è costata 0,47 USD secondo il suo rapporto; il costo di pi non è stato rilevato.
- Provati solo pezzi semplici: niente filettature, superfici complesse o pezzi con più corpi. Una sola prova per agente.
- La prima costruzione ha richiesto circa 10 s, le operazioni successive da meno di 1 s a pochi secondi.

## Recommendations

- Decisione registrata in [ADR-001](../adr/ADR-001-solidcraft-come-cad.md); regole operative in `docs/design/integrations.md`.
- `TEC-003`: configurazione MCP versionata per i due agenti con `--headless --allow-path --require-allow-path`, eccezione in `.gitignore` per `.pi/mcp.json`, scelta della cartella del progetto attivo, controllo della versione, `.gitattributes` per `*.sc`, esclusione di `*.sc.bak` e dei file di lock.
- `US-004`: parametri per ogni misura delle specifiche, espressioni al posto dei numeri, uso di `skill_reference`.
- `US-005`: non fidarsi del codice di uscita; controllare `closed`, numero di corpi, ingombro, fori e spessore minimo contro valori attesi.
- `US-006`: nomi di export fissi, un controllo di `closed` prima dell'export, tolleranza sul volume delle mesh.

## Sources

- <https://github.com/tangency-labs/solidcraft/releases/tag/v0.73.0>
- <https://github.com/tangency-labs/solidcraft/blob/v0.73.0/docs/mcp.md>
- <https://github.com/tangency-labs/solidcraft/blob/v0.73.0/docs/design-container.md>
- <https://github.com/tangency-labs/solidcraft/blob/v0.73.0/docs/book/src/guide/files.md>
- <https://pypi.org/project/solidcraft/>
- Guida integrata: `solidcraft-cli --help`, `solidcraft-cli skill solidcraft-modeling`, `pi mcp --help`
