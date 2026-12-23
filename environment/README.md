# Environments

Use the [installation instructions](../README.md) for the v0.3.1.post1 package. The interpreter for the numerical checks was Python 3.11.17 on Windows with NumPy 2.4.6, SciPy 1.17.1, trimesh 4.9.0, NetworkX 3.6.1 and CPU torch 2.8.0. Use a single numerical thread. The historical constraints in `review-constraints.txt` identify an earlier environment. Use the pinned dependencies in the current `pyproject.toml` for this edition.

## Historical native runtime

The saved E2-1 native record identifies Python 3.12.12, Linux x86_64 (WSL2 kernel
6.6.114.1, glibc 2.39), torch 2.8.0, NumPy 2.3.5, SciPy 1.18.1 and pymomentum 0.1.0,
with CPU execution and no CUDA runtime. `native-observed.json` preserves those
observations without personal paths. It is an observed environment record, not a
portable dependency lock. This distinct historical environment has not been
recreated by the public installer. In particular, the base package's analysis
NumPy/SciPy pins are not a claim about the historical native versions.

The `native` extra adds torch 2.8.0 and h5py 3.15.1 for optional component tests
and D-FAUST input reading; it does not install MHR, pymomentum, model assets or
the exact historical native runtime. For actual native use, separately provision
the official MHR revision and its upstream runtime, compare observed versions and
verify code/assets against `configs/model_hashes.json`. Never silently substitute
a newer model. Source fitting resource guards require Linux. The native loader
uses CPU, one torch thread and the requested frozen seed.

## Optional historical waist comparator

clad-body is pinned by revision and every consumed Python-file hash. Its upstream
packaging requires Python >=3.12 and a newer trimesh version, while the historical
comparison imported its source into the recorded Python 3.11 / trimesh 4.9.0
analysis environment. These requirements are inconsistent; silently upgrading
trimesh would change the frozen comparison environment.

A separate compatibility check installed the exact upstream distribution without
its dependency solver and confirmed all pinned source bytes plus the 61%-height
convex-hull measurement on an invented prism. The historical exception does not establish general compatibility. Obtain the upstream source under the applicable terms and check the pinned bytes. The published [historical environment record](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/tree/d06408f85f5231c8e1be6684e247538516479303/environment/README.md) gives the earlier comparator commands. No provider software or assets accompany this package.
