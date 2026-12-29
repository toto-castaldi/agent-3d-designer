# REQ-NFR-004 — Riproducibilità degli export

**State:** Active

Gli export non sono versionati in git: devono potersi rigenerare da un clone pulito a partire dal sorgente versionato e dalla versione dichiarata di SolidCraft, o da una più recente adottata dopo i test (`REQ-NFR-005`).

Si verifica rigenerandoli e confrontando dimensioni e volume entro la tolleranza definita nel design.
