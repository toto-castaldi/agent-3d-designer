# Data model

Modello concettuale.

- **Progetto 3D:** nome univoco, descrizione, stato. Corrisponde a `projects/<nome>/`.
- **Specifiche:** una per progetto; misure dell'oggetto da accoppiare, misure e assunzioni accettate del pezzo, con tolleranza, in millimetri o gradi, vincoli, criteri di verifica, conferma del maker.
- **Sorgente:** un file `model.sc` per progetto, con parametri collegati alle misure delle specifiche.
- **Verifica:** elenco dei controlli con valore atteso, valore misurato ed esito; identifica le versioni di specifiche e sorgente esaminate.
- **Export:** file STL, 3MF e STEP derivati dal sorgente, ignorati da git.

## Cartella di progetto

`uv run agent-3d new <nome>` crea la struttura standard:

```text
projects/<nome>/
├── specs.toml   specifiche da compilare
├── notes.md     note libere del maker e dell'agente
├── exports/     STL, 3MF e STEP rigenerabili; in git resta solo .gitkeep
├── model.sc     sorgente SolidCraft, creato dalla modellazione e non da `new`
├── renders/     immagini PNG del sorgente, create da `render` e ignorate da git
├── checks.toml  interrogazioni che misurano i criteri, scritte dall'agente e non da `new`
└── verification.toml  rapporto della verifica, scritto da `verify` e non da `new`
```

- **Nome:** solo kebab-case, cioè lettere minuscole senza accenti, cifre e trattini singoli tra le parole (`staffa-mensola`). Ogni altro nome è rifiutato con la proposta della forma corretta, se esiste, senza conversione automatica. La regola è la stessa per `new` e `use`.
- **Creazione:** un nome non valido o già presente in `projects/` è un errore e non modifica nulla; se la scrittura fallisce a metà, la cartella parziale viene rimossa.

## Specifiche (`specs.toml`)

Un solo file TOML, leggibile con `tomllib` della libreria standard:

| Chiave | Contenuto |
| --- | --- |
| `unit` | sempre `"mm"`, l'unità di ogni misura che non ne indica una |
| `description` | breve descrizione del pezzo |
| `[missing]` | misure necessarie ancora da chiedere: `nome = "che cosa serve sapere"`, senza valore |
| `[object]` | misure dell'oggetto da accoppiare, fornite dal maker: `value`, `tolerance` e, se serve, `tolerance_reason` e `unit`, come in `[measures]` |
| `[measures]` | misure del pezzo fornite dal maker: `nome = { value = …, tolerance = … }`, con la tolleranza come scarto ammesso (±); `tolerance_reason`, il motivo, solo se la tolleranza è proposta dall'agente e accettata |
| `[assumptions]` | misure del pezzo proposte dall'agente e accettate dal maker: `value`, `tolerance` e `reason`, il motivo |
| `unit` di una misura | facoltativa: `"deg"` per un angolo, in gradi; se manca vale `"mm"` |
| `from` di una misura o assunzione del pezzo | facoltativa: il nome della misura di `[object]` da cui deriva |
| `[printing]` | `constraints`, elenco dei vincoli di stampa, oppure `no_constraints = true` se il maker dichiara di non averne |
| `[[criteria]]` | un criterio di verifica: `check`, che cosa si misura sul modello, e `measure`, il nome della misura o assunzione da cui prende valore atteso e tolleranza |
| `[confirmation]` | conferma del maker: `date` e `fingerprint`; la scrive solo `agent-3d confirm-specs` |

Un progetto nuovo non contiene misure: gli esempi sono solo nei commenti.

- **Nomi delle misure:** minuscole senza accenti, cifre e `_`, iniziando con una lettera, perché diventano parametri usati nelle espressioni di SolidCraft. Un nome compare in una sola sezione tra `missing`, `object`, `measures` e `assumptions`.
- **Valori:** `value` e `tolerance` sono numeri maggiori di zero; quelli di un angolo sono minori di 180.
- **Oggetto da accoppiare:** le sue misure non sono quote del pezzo. Non hanno criterio né parametro, `check-model` e `verify` non le considerano e un criterio che vi rimanda è un errore. Fanno parte dell'impronta: se cambiano, la conferma decade. `from` documenta la derivazione; nessun comando ricalcola la quota.
- **Compatibilità:** `[object]`, `unit` e `from` sono facoltativi. Specifiche che non li usano restano valide, con la stessa impronta.
- **Complete:** nessuna voce in `[missing]`, `description` compilata, almeno una misura o assunzione del pezzo, vincoli di stampa dichiarati (anche come assenti), almeno un criterio, nessuna voce malformata o chiave sconosciuta.
- **Confermate:** complete e con `fingerprint` uguale all'impronta attuale, uno SHA-256 del contenuto senza `[confirmation]`. Commenti e impaginazione non contano; ogni altra modifica fa decadere la conferma.

`uv run agent-3d check-specs <nome>` esce con 0 solo se le specifiche sono confermate, altrimenti con 1 e il motivo: incomplete, con l'elenco di ciò che manca, non confermate o cambiate dopo la conferma. `uv run agent-3d confirm-specs <nome>` rifiuta specifiche incomplete e non modifica altro nel file.

## Sorgente (`model.sc`) e render

Ogni misura e ogni assunzione del pezzo è un parametro utente del sorgente, con lo stesso nome, lo stesso valore e la stessa unità, `mm` o `deg`.

`uv run agent-3d check-model <nome>` esce con 0 solo se le specifiche sono confermate, il sorgente si ricostruisce con almeno un corpo e non ci sono differenze. Sono differenze:

- una misura senza parametro, o con valore o unità diversi;
- un parametro che nessuna feature usa, nemmeno attraverso altri parametri;
- un parametro con unità e valore scritto in chiaro che non è tra misure e assunzioni del pezzo: sarebbe una misura non concordata. Parametri derivati da altri e conteggi senza unità sono ammessi.

Il comando non vede i numeri scritti direttamente nelle feature e non misura la geometria: lo fa la verifica.

`uv run agent-3d render <nome>` disegna il sorgente salvato in `renders/`: `iso.png`, `front.png`, `top.png` e `right.png`. Le immagini precedenti sono eliminate prima di iniziare, così dopo un errore non restano render di una versione vecchia. Non richiede specifiche confermate.

## Interrogazioni (`checks.toml`)

Dice come si misura sul modello ogni criterio delle specifiche. Lo scrive l'agente; non contiene mai un valore misurato, che viene sempre da SolidCraft.

```toml
[[checks]]
measure = "spessore"
check = "spessore della base"
query = "distance"
faces = ["F1:-z", "F1:+z"]
```

`measure` e `check` sono uguali a quelli del criterio. Un file malformato, una voce che non corrisponde a un criterio o un criterio ripetuto sono errori. `body`, il nome di un corpo, è facoltativo in ogni interrogazione e obbligatorio con `faces` se i corpi sono più di uno.

| `query` | Chiavi | Valore, in millimetri tranne `angle` |
| --- | --- | --- |
| `size` | `axis`: `x`, `y` o `z` | ingombro lungo l'asse |
| `distance` | `faces`: due facce | distanza tra piani paralleli, tra un piano e un asse parallelo o tra due assi paralleli, lungo la normale e senza limitarsi al contorno delle facce |
| `angle` | `faces`: due facce | angolo in gradi. Tra due facce piane è l'apertura tra le due, da 0 a 180: l'angolo dello spigolo in cui si incontrano, 0 se sono parallele e opposte. Con l'asse di un cilindro va da 0 a 90: 90 se è perpendicolare alla faccia piana, 0 se è parallelo |
| `diameter`, `radius` | `faces`: una o più facce cilindriche | diametro o raggio |
| `hole_diameter` | `features`: feature che creano i fori; `count`: numero di fori attesi | diametro dei fori, nel punto più stretto |
| `min_thickness` | nessuna | spessore minimo di parete, stimato da SolidCraft su punti campione |

`angle` vale solo per una misura in gradi, le altre solo per una in millimetri: altrimenti il controllo è «non eseguito».

Le facce si indicano con il nome di `model.faces`, che resta lo stesso quando cambiano i parametri; cambia se cambia la forma attorno alla faccia.

## Verifica (`verification.toml`)

`uv run agent-3d verify <nome>` richiede specifiche confermate e `model.sc`. Elimina il rapporto precedente, misura il sorgente salvato, rigenera i render e scrive il rapporto:

```toml
passed = false

[fingerprints]
specs = "sha256:…"
source = "sha256:…"

[[checks]]
name = "spessore"
description = "spessore della base"
outcome = "superato"
expected = 4.0
tolerance = 0.1
measured = 4.0
query = "distance faces=['F1:-z', 'F1:+z']"
```

I controlli sugli angoli hanno anche `unit = "deg"`; senza `unit` i valori sono in millimetri.

| Controllo | Superato se |
| --- | --- |
| `solido` | il modello si ricostruisce, ha almeno un corpo e sono tutti chiusi |
| uno per criterio, con il nome della misura | il valore misurato differisce da quello atteso al massimo della tolleranza, estremi compresi; se i valori sono più di uno conta il più lontano, che è quello riportato |
| `render` | l'agente ha guardato i render e registrato esito positivo e motivo |

- **`outcome`:** `superato`, `non superato` o `non eseguito`; `reason` dice il motivo. Sono «non eseguiti» una misura senza criterio, un criterio senza interrogazione, un'interrogazione che SolidCraft non può eseguire e i render non ancora guardati. Non ci sono deroghe.
- **Render:** `uv run agent-3d review-renders <nome> --passed|--failed --reason "…"` registra l'esito nel rapporto, solo se è ancora valido e i render esistono. Ripetere `verify` richiede di guardarli di nuovo.
- **Uscita:** `verify` esce con 0 se manca solo l'esame dei render, che non è ancora una verifica superata; `review-renders` esce con 0 solo se la verifica è superata.

- **`passed`:** `true` solo se tutti i controlli sono superati.
- **`fingerprints`:** ciò che è stato esaminato. `specs` è la stessa impronta della conferma, quindi commenti e impaginazione non contano; `source` è lo SHA-256 dei byte di `model.sc`.
- **Valida:** entrambe le impronte sono uguali a quelle attuali. Un file senza queste chiavi o non leggibile equivale a nessuna verifica; le altre chiavi sono ignorate nel calcolo dello stato.

## Export (`exports/`)

`uv run agent-3d export <nome>` richiede lo stato «modello verificato»; altrimenti rifiuta con lo stato e il motivo, senza toccare i file, e segnala se in `exports/` ne restano di un export precedente.

- **File:** `<nome>.stl`, `<nome>.3mf` e `<nome>.step`. Se i corpi sono più di uno, ogni corpo ha i suoi: `<nome>-<corpo>.<estensione>`, con il nome del corpo ridotto a kebab-case (`Body1` diventa `body1`). Due corpi che darebbero lo stesso file, o un nome senza lettere né cifre, sono un errore.
- **Confronto:** ogni file è riletto con SolidCraft e confrontato con il suo corpo nel modello. L'ingombro può differire al massimo di 0,01 mm per asse, il volume dello 0,1%; il contenuto deve essere chiuso. Le stesse tolleranze valgono tra due export rigenerati.
- **Triangoli di STL e 3MF:** la distanza massima dalla superficie è 0,001 × volume / area del corpo, tra 0,001 mm, il minimo di SolidCraft, e 0,005 mm. Così la perdita di volume resta entro la tolleranza, tranne in corpi curvi molto sottili (circa sotto 3 mm), che il confronto può rifiutare.
- **Pubblicazione:** i file del progetto già presenti sono eliminati prima di iniziare, quelli con altri nomi restano. I nuovi sono scritti in una cartella temporanea dentro `exports/` e spostati solo se tutti superano il confronto e la verifica è ancora valida: dopo un errore non resta alcun export.

## Stato del progetto

Lo stato non è salvato: si ricava dai file a ogni lettura. Vale la prima riga che corrisponde, cioè il passo più arretrato:

| Stato | Condizione | Motivo mostrato |
| --- | --- | --- |
| specifiche da completare | specifiche incomplete o non confermate, anche se `model.sc` esiste | punti da sistemare, da confermare o da riconfermare; «modello presente» se c'è `model.sc` |
| specifiche confermate | `model.sc` non esiste | nessuno |
| modello in lavorazione | verifica assente, non leggibile, non più valida o non superata | quale dei casi |
| modello verificato | verifica valida e superata | nessuno |

`uv run agent-3d list` elenca in ordine alfabetico le cartelle di `projects/`, escluse quelle nascoste. Un progetto è illeggibile se il nome non è valido, la cartella è un collegamento, `specs.toml` manca o non ha la struttura prevista, o un file non si può leggere: gli altri sono elencati comunque, poi il comando segnala quelli illeggibili su standard error ed esce con 1.
