# Turkish True Crime case dossiers

Live production requires a committed JSON case dossier under this directory. Supply its repository-relative path in the manual Phase 3 workflow, for example:

`research/dossiers/2026-11-30-example-case.json`

Required fields: `case_title`, `jurisdiction`, `case_status`, `as_of_date`, `sources`, `allegations`, `timeline`, `victims_protected: true`, `minors_protected: true`, `sensational: false`.

Each source needs a unique `id`, HTTPS `url`, `publisher` and `type`. Include at least two independent domains and publishers, including at least one court or official primary source. Every material allegation needs a legal status (allegation, investigation, charged, trial, convicted, acquitted, appeal, overturned, unresolved or unknown) and at least two independent source IDs. A conviction claim must cite a primary court/official source. Every timeline event needs a date, event description and source IDs.

Protect victims, minors and private individuals. Do not include private addresses, identifying details of protected people, graphic content or unsupported accusations. A dossier is not editorial approval; OpsHub approval remains a separate requirement. Synthetic fixtures are watermarked and never publishable.
