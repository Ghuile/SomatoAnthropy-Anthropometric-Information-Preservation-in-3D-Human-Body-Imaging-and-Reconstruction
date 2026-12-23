# SomatoAnthropy v0.4.0 • point calculations and evidence guide

Download [software_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/software_addendum.zip) and [data_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/data_addendum.zip) from the [v0.4.0 release](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.4.0). **Keep the original [SomatoAnthropy_Aggregates.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/SomatoAnthropy_Aggregates.zip) intact.** This is the 0.3.1 archive. The [reader wheel](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/somatoanthropy-0.3.1.post1-py3-none-any.whl) and [source ZIP](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/SomatoAnthropy_Reproducibility.zip) remain at 0.3.1.post1. Match the names, lengths and SHA-256 digests to [PAIR.csv](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/checksums/v0.4.0/PAIR.csv) before running code. The automatically generated source archives contain a different selection of files.

Use the [evidence guide](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/evidence/v0.4.0/README.md) to look up the precise source role, study check and stored result for each example.

These files extend the methods available for the SomatoAnthropy software **0.3.1.post1** and aggregate data **0.3.1**. Keep the extracted directories separate. The examples work offline with Python 3.11 and its standard library. The helper reports points only. It never fits a body, samples participants, makes a network request or produces bootstrap intervals.

## Five minutes with the examples

Verify the ZIP against a trusted external digest first. Extract into an empty directory of your choice. Keep the member names and use that directory for these commands, or quote the full path to each script from another working directory. No checkout or package installation is needed.

```text
python -I -B -S test_methods.py
python -I -B -S somato_methods.py fixture 3
python -I -B -S somato_methods.py fixture 6
python -I -B -S somato_methods.py fixture 14
```

Eleven unit tests should pass. They cover signs, interactions, reference weights, path order, input validation, access boundaries, rounding, exact zeros and incompatible series. Each example reads the matching `invented_*.json` beside the script. Each file contains three deliberately artificial groups. The small values are teaching inputs without physical interpretation. All outputs are JSON. Values in `points` are decimal strings rounded to nine places for consistent comparisons.

| Example | What to look for | Expected result |
|---|---|---|
| 3 | SMPL and CAESAR surface NINE − SCALE, then paired floor RMS NINE − SCALE | −2, +2 and +2 mm |
| 6 | Within-NINE early − delayed on the two paths, then the two interactions | −4 and +2 mm, then −3 and +3 mm |
| 14 | Canonical equal-path offset − P, first F0 and then F3 | −0.833333333 and +0.833333333 cm |

**Table 3.** Keep both registrations of each person together. For each path, subtract SCALE or LOCK from NINE on the fitted surface distance or absolute extent error. Use `abs(fitted − ref)` or `abs(t90 − ref)` with that registration's extent. For the cross-path endpoint, each arm supplies the mean squared distance between corresponding floor-aligned paths for one person. Take the square root per arm before differencing. Average the signed within-person contrasts. The saved series records 440 total updates and the control analysis records 100 continuation updates. A budget of 100 in that context counts only continuation. No geometry is reconstructed here.

**Table 6.** For each path and arm, take the absolute error of each canonical extent against its common source. Calculate early minus delayed, then the NINE change minus the SCALE change within the same person. Average those signed differences with a fixed total budget of 440. Both schedules change as specified by their protocols. This comparison cannot identify the effect of timing alone.

**Table 14.** Each path keeps its original source group. For rule j in {0, 3}, use `abs(offset − refj) − abs(Pj − refj)` in cm. Negative values favour offset on that comparison. F0 uses historical measurements. F3 uses the corrected source and, for fitted measurements, the corrected P site. The canonical P site remains fixed. Calculate both rules on the same support within each state. Average people inside each registration and give the two registration means equal weight. In the example, SMPL has one fallback and two profile groups. Giving its two strata equal weights would give the wrong answer. The supplied example makes no general ranking claim.

## Check rounded public estimates

For the commands below, put the archive beside the script or change the data argument to its absolute path. Obtain the exact **SomatoAnthropy_Aggregates.zip** data edition 0.3.1 identified by the included dataset citation. Supply a local file path explicitly. Only the intact release ZIP is accepted. Use an absolute path or a path without parent traversal, symbolic links, junctions or network shares. The expected SHA-256 is `8cd2e121b7a16d8d0652a8cea58df7d65c0a6800ba54f23924818638a190c930`.

```text
python -I -B -S somato_methods.py aggregate 2 --data SomatoAnthropy_Aggregates.zip
python -I -B -S somato_methods.py aggregate 3 --data SomatoAnthropy_Aggregates.zip
python -I -B -S somato_methods.py aggregate 6 --data SomatoAnthropy_Aggregates.zip
python -I -B -S somato_methods.py aggregate 14 --data SomatoAnthropy_Aggregates.zip
```

The four commands perform 46 operations against 70 targets. They should return `passed` equal to true with 4, 14, 10 and 18 comparisons of quantities, respectively. Each row gives the input fields, weights, divisor, calculated point, rounding bound and comparison targets. The target never enters the formula. Use the result identifier to find the corresponding scalar in `results.csv`. Display references use the row identifier and a zero-based position in the `cells` array in `table_rows.csv`. Only the point before the opening bracket is used. The earlier reader supplies the reported limits separately.

| Table | Inputs and calculation | Interpretation and example |
|---|---|---|
| 2 | Split cell 2 into LOCK and NINE in each historical panel and path. Subtract the first from the second and compare with cell 3. | Four MAE checks in cm, each within one panel of 12 at 100 continuation updates. This does not recover the surface limits. |
| 3 | Use 146 participants under the delayed schedule. Subtract the paired arm levels for each metric. WP8 saved levels support NINE − SCALE. WP1 revision levels support NINE − LOCK. Compare each with its own reported contrast and the corresponding printed point. | The saved floor levels give 6.694 − 3.425 = 3.269 mm. The printed floor contrast of +3.27 [2.51, 4.15] and alternate +3.269 [2.518, 4.132] mm retain different interval series. |
| 6 | Use the eight prospective T90 MAE levels in mm for the replication group of 20. Per path calculate both arm contrasts, both schedule changes and the four-term interaction directly from the levels. | Rounded SMPL levels give −19.291 and −6.266 mm for the NINE change and interaction. CAESAR gives −20.367 and −9.029 mm. The reported SMPL points are −19.290 and −6.265 mm. |
| 14 | In each of six original strata subtract F0 from F3. For each rule and state weight SMPL fallback and profile by 56 and 93 of 149. CAESAR has one group of 149. Divide the sum of the two path means by two. | Four CAESAR comparisons check identity only. The other 14 rows use arithmetic. The canonical results round to −0.179 and +0.014 cm. These checks concern the raw matched support. The separate source-matched sensitivity and other supports are outside the calculation. |

Each operand contributes half a unit in its last displayed decimal place multiplied by its absolute weight and divided by the divisor. Sum those bounds and add half a unit for the reference point. A gap within that sum passes the rounding check. Two predetermined fixed T90 changes also have an exact-zero requirement. For SMPL profile and CAESAR fallback the F3 and F0 operands must agree exactly and the reported change must be zero. Their display is 0[0,0]. The half-unit sum of 0.5010 cm for this integer display remains visible for context. A 0.001 cm change fails the additional check. Each comparison exposes `rounding_agrees`, `structural_zero_required`, `structural_zero_agrees` and their combined decision `agrees`. The exact check is null where it does not apply. The output preserves trailing digits in operands and targets. Computation uses decimal arithmetic. Arithmetic on rounded summaries can check consistency but cannot establish how the historical process ran, identify omissions or reproduce uncertainty. No excluded contribution is calculated. The two panel floor interval variants and other paired statistical series are not combined.

## Use the existing reader separately

Keep the release wheel and data ZIP together for the following commands. With Python 3.11 create a fresh virtual environment using `python -m venv reader-env`. Activate it with `.\reader-env\Scripts\Activate.ps1` in PowerShell or `. reader-env/bin/activate` on a POSIX shell. The reader supports an offline minimal installation.

```text
python -I -B -m pip install --no-index --no-deps ./somatoanthropy-0.3.1.post1-py3-none-any.whl
python -I -B -m somatoanthropy --data SomatoAnthropy_Aggregates.zip check
python -I -B -m somatoanthropy --data SomatoAnthropy_Aggregates.zip result FST-W8S-00195
python -I -B -m somatoanthropy --data SomatoAnthropy_Aggregates.zip claim PRINT-FSV-W8S-02323
python -I -B -m somatoanthropy --data SomatoAnthropy_Aggregates.zip lineage O-T90-all-F-WP4-indexed-F3
```

Expect 3,699 scalar rows, 3,916 indexed keys and 59 series. The schedule lookup returns −6.265 [−10.928, −2.010] mm. The last two commands locate the printed floor result and the indexed corrected canonical estimate of +0.014 [−0.104, +0.129] cm. Retrieval verifies recorded fields. The arithmetic commands above have a different purpose.

The minimal installation skips declared dependencies, so `pip check` will report them missing. For the reader's numerical dependencies, obtain compatible wheels and their dependencies in a trusted offline wheelhouse. In a separate environment use the following command with the extracted requirements file. This route is optional. The addendum requires none of those packages.

```text
python -I -B -m pip install --no-index --find-links ./wheelhouse --only-binary=:all: -r reader-requirements.txt ./somatoanthropy-0.3.1.post1-py3-none-any.whl
```

Refer to the unchanged release for optional native dependencies, source builds and their separate tests. Remove this extracted directory to stop using the addendum. Nothing is overlaid on either baseline.

## Restricted local adapter

Only use already authorised, fully aligned measurements. Obtain NOMO registrations and any required model or implementation rights directly under the applicable providers' terms. Obtain authorised derived measures, definitions and alignment from their lawful custodian where available. The source guide `ACCESS.md` in the data release lists providers. No institutional permission transfers to a downloader. No provider material, private measurements, model assets, SMPL-X fitter, ordered draws or complete native replay are included.

The adapter accepts only standard input, capped at 1 MiB, with an explicit `--authorised` acknowledgement. The acknowledgement cannot establish authority or verify real-world matching. Supply the document via a private local stream. Never include identifiers, file paths or extra fields. For example, from a shell that supports standard input redirection use

```text
python -I -B -S somato_methods.py restricted 6 --authorised < authorised.json
```

Use the corresponding invented JSON as the exact structural schema. Change `origin` to `authorised-local` and supply the complete aligned `groups` array, one element per person in fixed order. The two distinct paths must occur once each in every group. Lengths and errors use finite unsigned decimal strings with at most nine integral digits and twelve fractional places. Source and body measurements must be positive. Distances may be zero. No row is dropped. Keep the declared unit, design, table string and integer budget or null. Table 3 requires 146 groups, Table 6 requires 20 and Table 14 requires 149 with the original 56/93/149 group counts. Table 14 requires the same matched support for the two states. If alignment or availability differs, do not use this adapter. The program cannot detect a relabelled registration or an upstream unit mistake with a matching label.

The restricted route returns only point summaries and support. Retain all outputs privately under the input conditions. It has been exercised with invented inputs only. Exit status 0 means success, 1 indicates a failed comparison and 2 indicates rejected arguments or data.

## Catalogue, integrity and credit

`source_catalogue.csv` lists one row per role. A result can reference several roles through source_roles.csv in the evidence directory. Join on the case-sensitive `source_id`. The archived status records the availability of exact bytes under restricted access. It says nothing by itself about execution, revision or working-tree state. `historical_sha256=withheld` keeps the earlier identities private. For the four rows with documented reimplementations, `derivative_id=PORTABLE` and `derivative_sha256` identify this copy of `somato_methods.py`. These are newly written reductions. The digest covers the module alone. Fixture identities are in `MANIFEST.sha256`. Split `route` at each vertical bar to obtain command suffixes and append the explicit data argument for aggregate commands. A route illustrates only the specified subset of a role. The remaining rows provide metadata with inapplicable routes.

The manifest covers every other file in the extracted addendum. A matching internal manifest checks consistency. Authenticity requires a trusted digest obtained separately.

Credit Vasileios Nikolaou, Daqing Chen and Perry Xiao, *SomatoAnthropy: Preservation of Digital Anthropometric Information in 3D Human Body Reconstruction*. Cite the software and data editions actually used. Their original citation records, software copyright, terms and third-party notices are preserved in `attribution/`. The copy of the data terms uses absolute links to reach the citation, source guide and evidence guide in the original edition. The inherited NOTICE carries its original version label. The software metadata and citation in that directory identify the reader version. The top-level citation identifies the companion edition. No original fingerprint is published because the historical files have restricted access and lack separate disclosure clearance. See [edition terms](TERMS.md). The existing project grants distinguish project-owned software under MIT and covered documentation, invented examples and statistical summaries under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The new catalogue, point reductions, teaching inputs and guide describe changes from the existing materials. No new licence, third-party rights or authority to distribute restricted material are granted here.
