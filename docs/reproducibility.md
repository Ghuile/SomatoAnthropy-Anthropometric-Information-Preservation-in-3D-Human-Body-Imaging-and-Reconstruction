# Licensed input guide

The [published guide](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/tree/d06408f85f5231c8e1be6684e247538516479303/docs/reproducibility.md) documents historical commands and original numbering. Use [the current methods](revised_methods.md) for the local adapter, [acquisition](acquisition.md) for prerequisites and [the installation guide](../README.md) for the public aggregate checks. Keep authorised assets under a declared input root and outputs in a separate new directory. Each study requires its own original selection, linkage, saved state and ordered transformations. Use only trusted local configuration files.

First inspect availability without running analysis.

```text
python scripts/licensed_pipeline.py check --manifest configs/licensed_inputs.example.json
python scripts/licensed_pipeline.py --help
```

The example correctly reports `ready: false`. Copy it to an ignored local JSON
file and configure `input_root`, `files` (relative file path to SHA-256), `sources`
(experiment name to frozen record folder), and `aggregate_sources` (experiment
name to original table folder). `seed_records` maps an output record name to its
pinned input file, for analyses requiring saved prerequisites. Every consumed
input must remain within the declared root. Use a new output directory for each
operation; differing existing outputs are rejected.

The following actions are implemented. Supplying an action without `--execute`
only checks availability. Running one requires an explicit `--execute`, licensed
inputs and, where relevant, the separate native/comparator environment. Real-data
native fitting/regeneration was not run as part of release preparation.

| Action | Additional manifest keys and input schema |
|---|---|
| `geometry` | `geometry_records`: list of E1 records described in datasets.md, each with `record_id`, `subject_uid` and `evaluation_seed` |
| `repeated` | `repeated_records`: six `subject_uid`, `observation_uid`, `canonical_mesh` records/person; NPZ `vertices` in engineering metres and indexed `faces` |
| `waist` | `waist_records`, `atlas`, `region_masks`; records match the fields consumed by `experiments/waist01/measure.py:one`; saved mesh, skeleton, atlas, region and source-reference attachments are required |
| `continue-controls` | `native_jobs`, `native_seed`; each job has `job_id`, `parameters`, `policy` (B/C/D or E2-2 policy key), `source_mesh`, `source_to_working`, `initial_translation`; uses LOD1 and the frozen continuation |
| `replay` | `native_jobs`, `native_seed`, `t90_reference`; each job supplies `job_id`, `parameters`, `transform` and `stored`. The transform and both archived meshes are mandatory |
| `e5` | Saved E5 `catalogue.json` and `controls.json` as seed records; E1/E2/E3/E4/WAIST-01 source mappings used by the original analysis functions |
| `e5s1` | E5 `catalogue.json`, E4 `cohorts.json`, WAIST-01 `paired.json`, `e5-long.json`, `measurements.json`, E5 `source-agreement.json`, E1 `e5-method-records.json` and frozen source attachments, via experiment mappings |
| `e5s2` | E5-S1 `cohort.json`, E5 `catalogue.json`, WAIST-01 `measurements.json`; saved `height-qualification.json` as a seed record; original height qualification must be supplied |



For replay use `transform` with exactly `scale` (positive isotropic scalar), `translation_m` (three coordinates), `axis` equal to Y and `unit` equal to m. The `stored` object gives two pinned NPZ paths, `fitted` and `canonical`, each containing `vertices` in working metres and indexed `faces`. The fitted vertex transform is 0.01 × scale × native centimetres + translation. Canonical vertices have the same scale, no fitted translation and a subtracted minimum Y. Comparison requires identical topology and a maximum absolute error of 10⁻⁶ m per coordinate, a numerical check for float32 arithmetic on metre-scale bodies. The saved skeleton stays in the native frame. Do not substitute a rotated or anisotropically scaled input.

The historical check returned zero indexed discrepancy on 14 of 15 attempted records. Another 27 records were unavailable in advance. The NHANES-conditioned exception omitted scale and translation. Restoring both recovered the stored vertices arithmetically, and a separate one-state native replay with that transform gave zero. The current invented-array test checks the transform and rejection logic only. The model-dependent adapter remains unexecuted here.

The private file contracts depend on the retained functions and the provider-specific records. A successful manifest check establishes the availability of listed bytes alone.
