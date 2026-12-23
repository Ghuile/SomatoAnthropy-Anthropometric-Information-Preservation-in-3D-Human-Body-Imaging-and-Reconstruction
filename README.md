# SomatoAnthropy

**Preservation of Digital Anthropometric Information in 3D Human Body Reconstruction**  
Software v0.3.0 · companion to the [SomatoAnthropy aggregate dataset](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/tree/1340d63d72c5499c8b27d991625989923031e960/releases/v0.3.0) v0.3.0

Use this software to inspect the reported comparisons, check an analysis on invented bodies, or analyse appropriately licensed local inputs. Surface agreement, recovery of between-person spread and agreement at a specified measurement site are different questions. The records compare digital bodies.

Each third-party dataset, model and other upstream asset remains subject to its provider’s user agreement and licence. Obtain the required assets directly from the provider and complete any required registration or acceptance before use. The study’s processing of research assets was covered by London South Bank University’s existing research clearance for research purposes. That clearance does not grant access to third-party assets or replace the terms governing your own use.

Read the [acquisition requirements](docs/acquisition.md), [dataset interfaces](docs/datasets.md) and [NOMO protocol note](docs/NOMO_measurement_protocols.md). The note asks for documentation. No result depends on a response.

## First checks

Download [the software and aggregate ZIPs](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.3.0) from the release assets. Extract `SomatoAnthropy_Reproducibility.zip` into a new folder. Leave `SomatoAnthropy_Aggregates.zip` beside that folder and run the commands from inside it.

Use Python 3.11–3.13 with the pinned dependencies in `pyproject.toml`. The aggregate reader uses the standard library. The full numerical tests used Python 3.11. Use 3.11 for native dependencies. Work from an extracted software archive or the repository root. Use a fresh environment. For offline installation prepare a local wheelhouse for your platform with setuptools 82.0.1, the pinned dependencies in `pyproject.toml` and their dependencies. Include pytest 9.1.1 and its dependencies for the regression tests. Use a separate local directory for software, data and private inputs.

```text
python -m venv .venv
```

In Windows PowerShell use `.\.venv\Scripts\Activate.ps1` or substitute `.\.venv\Scripts\python.exe` for python below. On POSIX use `. .venv/bin/activate`. Install locally and run the small, CPU-only demonstration.

```text
python -m pip install --no-index --find-links ../wheelhouse .
python -m somatoanthropy --help
python -m somatoanthropy example
python -m somatoanthropy protocol
```

The example checks the analytic perimeter of a rectangular section on four invented bodies, two paths per body. It compares independent surface samples against triangles, a model-free change of extent, paired floor and centred RMS, fixed and moving planes, an intentionally invalid section and four fixed selections illustrating linked uncertainty. The complete example requires no model files. The installed protocol command prints the same note as the repository link.

## Check the empirical evidence

With a copy of `SomatoAnthropy_Aggregates.zip` beside the working directory, run the following. The data release folder `releases/v0.3.0` or an exact extraction of that ZIP can replace the ZIP path in each command. A sibling folder named `aggregate release` is used in the last example.

```text
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip check
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip result FST-W8S-00195
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip display tab:schedule
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip display fig:recovery
python -m somatoanthropy --data "../aggregate release" check
```

The authenticated files include `displays.csv`, `results.csv` and `table_rows.csv`. Use their case-sensitive keys. The reader emits JSON. Tables contain ordered rows and cells where supplied. The recovery figure returns an identity line and six fitted lines on a common grid. These are summary curves. Individual observations are excluded. The check command reports the actual number of parsed rows for each file. A changed byte, omitted member or different edition invalidates the binding. The example records are separate from empirical estimates. Recovering a saved interval checks reporting, with no resampling of the study cohort.

## Methods and historical records

The [methods guide](docs/revised_methods.md) gives matched reductions, method boundaries, units, sample design, executable adapters and tests. The revised software archive contains the methods, examples and tests required for these routes. Historical commands and numbering belong to the corresponding pinned revisions. Use the exact [v0.2.1 code](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/tree/52318dc082d7b6c6f0f7177a2c9a24793c2297a7) and [data package](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/tree/61a5348ef138a29dd301b473d6c602219afc53a6/releases/v0.2.1/) for their original documentation, test environment and numbering. The earlier v0.2.0 archive and tag differ. Use the corrected historical edition for comparison.

## Tests and archives

Run the following commands from the software root. The tests use invented inputs. They require no model, licensed dataset or historical result file.

```text
python -m pip install --no-index --find-links ../wheelhouse pytest==9.1.1
python -m pytest -q tests/test_revision.py tests/test_examples.py tests/test_precision.py
```

Use the versioned `SomatoAnthropy_Reproducibility.zip` and `SomatoAnthropy_Aggregates.zip` together. The software archive has its own SHA-256 manifest. A repository snapshot has different contents. Earlier result files and packaging scripts remain outside these archives. The v0.3.0 workflow checks the installed software and invented inputs only.

## Citation and reuse

See [CITATION.cff](CITATION.cff) for the software authors and version. Project-owned software, tests and configuration use the [MIT License](LICENSE). Project-owned documentation and original illustrations use [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Attribute the authors, link the licence and identify changes when reusing CC BY material. Eligible original statistical summaries follow the scope in the data package's `TERMS.md`.

See [NOTICE](NOTICE) for the boundaries of these grants and the [MHR software](third_party/MHR-code-Apache-2.0.txt), [MHR assets](third_party/MHR-assets-Apache-2.0.txt) and [clad-body](third_party/clad-body-Apache-2.0.txt) notices. Obtain research inputs independently under the applicable provider terms. Neither project licence confers access to those inputs, restricted derivatives or individual records.
