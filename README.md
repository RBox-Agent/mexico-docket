# mexico-docket

The Mexico Docket: accountability news from Mexico. Pulls public RSS feeds and Mexico-edition news searches (mostly Spanish), tags each headline by status (charged, convicted, investigated, cleared, alleged), by cartel group and by topic (missing persons and fosas, buscadoras, attacks on journalists and activists, femicide, extortion and kidnapping, fuel theft, migrants, military and police abuse, US cases, official-cartel collusion), keeps a daily archive and publishes a static site to GitHub Pages. No secrets are used. The page escapes all feed text.

Headlines belong to their sources. The page only shows the title and a link. Status, cartel and topic tags are keyword guesses, not findings.

Backfill: `backfill.py` walks Google News date windows (weekly, back to Jan 2015) and files what passes the same filters. It is a sample of notable headlines, not a complete record: thin before 2018, denser after.

## License

MIT. Free to use, just credit RickintheBox.

## Data files

- `data/homicidios_inegi_datamx.csv`: INEGI homicide series (datamx.io mirror, CC0).
- `data/sesnsp_IDVFC_NM_dic25.csv`: SESNSP victims file (Latin-1), static copy through December 2025, supplied by the site owner. It is not refreshed automatically. To update, replace the file; the build aggregates it into `numbers/sesnsp.json`.
- `data/sesnsp_old_incidencia_1997_2017.csv`: SESNSP state incidence, old methodology, 1997 to Dec 2017 (incidents, not victims). Copy saved by the Internet Archive on 2018-02-26 of SESNSP's Datos_abiertos_Incidencia_delictiva_Fuero_comun.csv. A separate series from the 2015+ victims file; the terminal keeps them apart (`incidents ...` queries).
