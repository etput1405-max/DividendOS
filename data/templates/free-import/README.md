# Free import templates

Copy the five CSV files into `data/private/free-import/`, then replace the
header-only contents with lawfully obtained owner data.

Do not commit real imported data. The private directory is ignored by Git.
Source values remain text at acquisition time; these templates do not define
accounting interpretation or scoring behavior.

Validate a populated bundle with:

```bash
python -m dividendos provider-check --provider csv
```

The command intentionally fails when any required dataset is empty.
