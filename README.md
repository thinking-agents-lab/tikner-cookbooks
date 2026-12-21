# Tikner Cookbooks

A collection of notebooks showcasing some effective ways of using Tikner.

## Validate a contribution

From the checkout root in a Python 3.12 virtual environment, run:

```sh
python -m pip install --only-binary=:all: -r .github/requirements-checks.txt
python -m unittest discover -s tests
python scripts/check_cookbooks.py
```

Stage new files first. The check reads working copies of tracked files.
PackReady checks local Markdown file and image paths without fetching URLs
or verifying heading anchors. Remove trailing whitespace except for two-space
Markdown hard breaks. Use one PEP 508 dependency per requirements line.

Save notebooks as format 4, clear outputs and execution counts, and remove
widget state and timing or display metadata. Validation never runs cells.
Run live examples manually only after reviewing their service calls and costs.
The checks flag common credential patterns without printing matched values.
They cannot guarantee that every secret is caught.

## License

MIT License