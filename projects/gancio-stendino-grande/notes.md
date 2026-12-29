# Note — gancio-stendino-grande

- Ricostruito dal modello FreeCAD del maker (`gancio-stendino-grande.FCStd`), che non è nel repository; lo STL e il 3MF di Bambu Studio del maker contengono la stessa geometria. Il pezzo è stato riconosciuto dalle foto dei due ganci montati. La geometria è rifatta con feature parametriche, nessuna mesh è importata.
- Ingombro uguale all'originale, 56 x 49 x 34 mm. Volume 18267,6 mm³ contro 18265,7.
- Distanza tra le superfici, su 20000 punti e in entrambi i versi: in media meno di 0,001 mm.
- Unica differenza di forma: il bordo arrotondato esterno del foro, dove incontra lo spigolo tra la punta e la faccia inclinata, si scosta fino a circa 0,6 mm in una zona di pochi millimetri. SolidCraft non arrotonda i due lati insieme, quindi sono due raccordi separati dello stesso raggio.
- `lunghezza` è la somma di `luce` e degli spessori dei due bracci: per allargare il gancio si cambia `luce`.
- `profondita` sposta il foro e lo spigolo interno del braccio posteriore, non il gomito esterno: se cambia, va rivista anche `quota_gomito`.
- Il modello è in piedi, come in uso: piastra in basso e bracci in alto. L'originale FreeCAD era coricato su un fianco; lo ruota l'ultima feature, «In piedi, come in uso». Anche gli export escono in piedi: l'orientamento di stampa si sceglie nello slicer.
