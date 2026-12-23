# SomatoAnthropy

**Preservation of Digital Anthropometric Information in 3D Human Body Reconstruction**

## Companion edition v0.4.0

In 146 participants, regional adjustment reduced mean fitted surface distance by 0.54 mm on SMPL-NICP and 0.53 mm on CAESAR-NICP relative to global scaling. After transfer to the arms-out pose, mean cross-path disagreement increased by 3.27 mm (exploratory 95% interval 2.51 to 4.15 mm). The [evidence guide](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/evidence/v0.4.0/README.md) traces this Table 3 result, the Table 6 schedule changes and the Table 14 waist comparison. The [methods guide](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/methods/v0.4.0/README.md) gives three invented examples and checks on rounded aggregate values.

Download [software_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/software_addendum.zip) and [data_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/data_addendum.zip) from the [v0.4.0 release](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.4.0). **Keep the original [SomatoAnthropy_Aggregates.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/SomatoAnthropy_Aggregates.zip) intact.** This is the 0.3.1 archive. The [reader wheel](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/somatoanthropy-0.3.1.post1-py3-none-any.whl) and [source ZIP](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/SomatoAnthropy_Reproducibility.zip) remain at 0.3.1.post1. Match the names, lengths and SHA-256 digests to [PAIR.csv](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/checksums/v0.4.0/PAIR.csv) before running code. The automatically generated source archives contain a different selection of files.

Extract the software addition to an empty directory called methods and the data addition to evidence. Keep the original software_addendum.zip as well. With Python 3.11, run these commands from the directory containing the two folders and ZIPs.

~~~text
python -I -B -S methods/somato_methods.py fixture 6
python -I -B -S methods/somato_methods.py aggregate 6 --data SomatoAnthropy_Aggregates.zip
python -I -B -S evidence/validate.py --data SomatoAnthropy_Aggregates.zip --software software_addendum.zip --key FST-W8S-00195
~~~

The invented SMPL interaction is −3 mm. For Table 6, the rounded study levels give −6.266 mm and the stored interaction is −6.265 mm. The difference is consistent with rounding. The independent_check field describes the study check. Individual records and ordered draws remain restricted, so these public commands do not recalculate intervals.

See the [software terms](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/methods/v0.4.0/TERMS.md) and [data terms](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/evidence/v0.4.0/TERMS.md). Cite the companion edition and the original versions used.

## Original reader and numerical package

Version 0.3.1.post1 provides a reader for published aggregate results, executable checks on invented inputs and analysis components for separately authorised data. The reader can verify stored estimates and trace their sources. Repeating the participant analyses requires additional inputs. See [the capability table](docs/capabilities.csv) for the limits of each route.

## Choose the files

Download `SomatoAnthropy_Reproducibility.zip` and `SomatoAnthropy_Aggregates.zip` from [the v0.3.1.post1 release](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.3.1.post1). Use the named assets and retain their filenames. The automatically generated source archives contain a different selection of files. For the reader alone, the wheel `somatoanthropy-0.3.1.post1-py3-none-any.whl` can replace the software ZIP. The [Hugging Face edition](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/tree/8e730d3f93207f6567f8f4bd2f0db6f00b06da0a/releases/v0.3.1) contains the same 21 data files unpacked.

## Quick check without numerical dependencies

Create a Python 3.11–3.13 virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows PowerShell or `. .venv/bin/activate` on POSIX. With the wheel and data ZIP in the current directory, run

```text
python -m pip install --no-index --no-deps ./somatoanthropy-0.3.1.post1-py3-none-any.whl
python -m somatoanthropy --data SomatoAnthropy_Aggregates.zip check
python -m somatoanthropy --data SomatoAnthropy_Aggregates.zip result FST-W8S-00195
```

Expect 3,699 scalar results and 3,916 indexed keys. The schedule result is −6.265 mm [−10.928, −2.010]. This minimal installation deliberately omits the numerical dependencies listed in package metadata. A `pip check` in this environment will report those missing packages. Use the full installation below for numerical tests.

## Install the numerical package in a fresh environment

Version 0.3.1.post1 declares NetworkX for the Trimesh contour calculation in the invented example. The aggregate data remain at v0.3.1. If using the [original v0.3.1 software](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.3.1), run `python -m pip install networkx==3.6.1` alongside the numerical installation. For that original source ZIP offline, use `python -m pip install --no-index -f ../wheelhouse networkx==3.6.1 .` with the NetworkX wheel included. Reading the tables alone does not require NetworkX.

Use Python 3.11 for the tested numerical route. Extract the software ZIP into a new directory, leave the data ZIP beside it and work in the directory containing `pyproject.toml`. The remaining commands assume this layout. Create a virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows PowerShell or `. .venv/bin/activate` on POSIX. Choose one installation route.

For a normal source installation with dependency resolution use

```text
python -m pip install .
```

For offline use, first prepare a platform-matched wheelhouse containing setuptools 82.0.1 and the pinned NumPy, SciPy, trimesh, NetworkX and PyYAML builds in `pyproject.toml`, including dependencies. Install from the local source with

```text
python -m pip install --no-index --find-links ../wheelhouse .
```

An already built local wheel can replace the final dot. Use `../somatoanthropy-0.3.1.post1-py3-none-any.whl` if it is beside the extracted folder. The reader itself needs only the Python standard library. For a reader-only environment, `python -m pip install --no-index --no-deps ../somatoanthropy-0.3.1.post1-py3-none-any.whl` skips numerical dependencies. The example and numerical tests need the full installation.

## Read a result

```text
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip check
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip display tab:schedule
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip result FST-W8S-00195
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip result T-modelsupp-1-01
```

Both the v0.3.0 and v0.3.1 data ZIPs support these commands. Use one edition at a time, keeping its original filename. An exact extracted data directory also works. The software authenticates the complete packaged inventory before parsing any row. The schedule display gives the Table 6 comparisons. On the 20-person SMPL path, the early-minus-delayed change in the NINE-minus-SCALE contrast in canonical mean absolute error was −6.265 mm [−10.928, −2.010]. This is an interaction. The final command retrieves the first panel’s CAESAR-NICP comparison of MHR and SMPL-X, including the fitted surface contrast of −0.546 mm [−0.700, −0.385].

For the v0.3.1 archive only, inspect the reported interval, a historical fixed source group and a strict-reference sensitivity with

```text
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip claim PRINT-FSV-W8S-02231
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip claim FIX-SMPL-fallback-T90-F3-F0
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip claim O-Fitted-all-WP3-strict-matched_diagnostic
```

Expect −0.54 mm [−0.58, −0.50], +1.027 cm [+0.345, +1.851] and −1.979 cm [−2.726, −1.278], respectively. A printed result and a later scalar can have different interval identities. These commands return saved summaries. No fitting or resampling takes place.

## Trace a stored result

Use the v0.3.1 data archive for these commands.

```text
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip lineage PRINT-FSV-W8S-02231
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip lineage FSV-W8S-02231
python -m somatoanthropy --data ../SomatoAnthropy_Aggregates.zip lineage ATLAS
```

Each response joins the indexed claim to its stored record and method family. Read the print interval from cell 2 of T-expanded-1-01, counting from zero. The linked scalar uses a different interval series. ATLAS describes scope only. See LINEAGE.md in the data ZIP for the 3,916 keys and the limits of execution attribution. The checking version identifies this reader. Repeating the original analyses would also require the appropriate inputs and implementation.

The [capability table](docs/capabilities.csv) describes 30 checks and limitations. For D, use `display text:HBW` for ten HBW families, including fitted surface change at SCI-WP1-outcomes-00082 and T90 extent MAE change at SCI-WP1-outcomes-00090. For G, use `display text:history` and select the six records with experiment G. Phase A uses `display tab:expanded` for the delayed comparison in 146 NOMO people.

## Check the implementation

Install pytest 9.1.1 before running the tests. The differentiable fixture needs CPU torch 2.8.0 and skips if torch is absent. For a connected x86-64 Linux environment with Python 3.11, the extra installation commands are

```text
python -m pip install pytest==9.1.1
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0+cpu
```

Use one CPU thread. Set `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and `NUMEXPR_NUM_THREADS` to 1 before starting Python. When offline, include the test wheels and their dependencies in the wheelhouse and install them with `--no-index --find-links ../wheelhouse`.

```text
python -m somatoanthropy example
python -m pytest -q
```

The example reports four invented groups with two paths each and a deliberately invalid `NO_INTERSECTION` section. The full test run includes 33 checks. Review the skip summary if the differentiable fixture did not run. [Methods and limitations](docs/revised_methods.md), [capabilities](docs/capabilities.csv), [runtime notes](environment/README.md) and the [licensed input guide](docs/reproducibility.md) distinguish tested components from saved results and external workflows.

The software ZIP includes tests with an invented archive pair. The following separate check uses a real archive with the installed reader. It checks the edition, support, interval identity, selected study results and restrictions on lookup.

```text
python -I -B tools/verify_pair.py ../SomatoAnthropy_Aggregates.zip --edition 0.3.1
```

To verify the same edition directly from Hugging Face, use the explicit online option. It fetches the 21 pinned files without a token, checks their lengths and SHA-256 hashes and uses a temporary directory. Local pair verification works offline after installation.

```text
python -I -B tools/verify_pair.py --hub --edition 0.3.1
```

For the earlier data archive, keep a separate directory and use `python -I -B tools/verify_pair.py ../v0.3.0/SomatoAnthropy_Aggregates.zip --edition 0.3.0`. The 0.3.1.post1 reader supports both editions. The original 0.3.0 reader supports only its matching data.

## Rebuild the software distribution

Start from the v0.3.1.post1 checkout or a clean extraction of the software ZIP. Run `python -I -B tools/package_archive.py ../rebuilt.zip` with a fresh output path. The builder uses a fixed member list, normalised ZIP metadata and a SHA-256 inventory. Compare member checksums across runtimes because compression can differ.

Build the wheel from a fresh extraction of the 172-member software ZIP. A direct build from the entire repository also collects historical modules `aggregate.py` and `claims.py` outside this distribution. In a Python 3.11 environment with setuptools 82.0.1 installed, set `SOURCE_DATE_EPOCH` to `1797984000` and run

```text
python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir ../rebuilt-wheel .
```

The workflow tests invented inputs on Python 3.11, 3.12 and 3.13. Pushes to `main` and manual runs also rebuild the software archive twice and verify the pinned Hub edition with the installed reader. Consult the workflow run for the outcome of each job.

## Access and history

London South Bank University confirmed that using the datasets in this research did not require separate ethics committee review. The study used existing records without participant recruitment or contact. Research clearance grants no rights to redistribute the inputs. Obtain each external dataset and model under its provider’s own agreement. See [acquisition](docs/acquisition.md), [dataset interfaces](docs/datasets.md) and the [protocol note](docs/NOMO_measurement_protocols.md).

For v0.3.0 see [the archived software](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/tree/d06408f85f5231c8e1be6684e247538516479303), [the matching aggregate dataset](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/tree/1340d63d72c5499c8b27d991625989923031e960/releases/v0.3.0), and [the software and aggregate ZIPs](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.3.0).

Use the exact [v0.2.1 code](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/tree/52318dc082d7b6c6f0f7177a2c9a24793c2297a7) and [data package](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/tree/61a5348ef138a29dd301b473d6c602219afc53a6/releases/v0.2.1/) for their original documentation, test environment and numbering. The earlier v0.2.0 archive and tag differ. Use the corrected historical edition for comparison.

## Citation and reuse

See [CITATION.cff](CITATION.cff) for the software authors and version. Project-owned software, tests and configuration use the [MIT License](LICENSE). Project-owned documentation and original illustrations use [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Attribute the authors, link the licence and identify changes when reusing CC BY material. Eligible original statistical summaries follow the scope in the data package's `TERMS.md`.

See [NOTICE](NOTICE) for the boundaries of these grants and the [MHR software](third_party/MHR-code-Apache-2.0.txt), [MHR assets](third_party/MHR-assets-Apache-2.0.txt) and [clad-body](third_party/clad-body-Apache-2.0.txt) notices. Obtain research inputs independently under the applicable provider terms. Neither project licence confers access to those inputs, restricted derivatives or individual records.
