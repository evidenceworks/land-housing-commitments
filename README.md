# Land and housing commitments when planning procedures change: Evidence from Germany

Data and code for a comparison of municipal land and housing commitments following Germany’s July 2023 planning judgment. The main observation period ends November 24, 2026.

## Reproduce

[Open in Colab](https://colab.research.google.com/github/evidenceworks/land-housing-commitments/blob/v1.0.0/notebooks/reproduce.ipynb) and run all cells. The notebook verifies the analytical files, reproduces 216 results and exports `housing-results.zip` containing five result files.

For a local checkout, run `python code/reproduce.py --out results` with Python 3.9 or later. The calculation uses the standard library.

## Data

- `data/tables/`: the 14 sheets of Data S1, including `Guide.csv` and `Sources.csv`.
- `data/`: linked commitment histories, date pairs, source locators, publication dates and Bornkamp cost components.
- `reference/`: numerical results for comparison. In `outcome-assignments.csv`, 0 denotes neither later act established, 1 adoption only and 2 adoption with legal effect. Assignments are possibilities, without probabilities.

The data contain derived observations with citations to the original public records. See `LICENSE` and `third-party.md` for reuse and attribution.
