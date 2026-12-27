# SomatoAnthropy

**Does a closer fit mean two 3D models will agree better in a new pose?**

We compared two 3D reconstructions of each of 146 people. Adjusting body regions separately brought each model closer to its source than resizing the whole body by a single scale factor. Yet when we moved both models into the same arms-out pose, they disagreed more.

![Table 3 in 146 people. With regional adjustment versus global scaling, mean surface distance fell by 0.54 mm on SMPL-NICP and 0.53 mm on CAESAR-NICP. After transfer, mean floor-aligned disagreement rose by 3.27 mm, with an exploratory 95% interval of 2.51 to 4.15 mm.](docs/images/comparison.png)

[Understand the result](#understand-the-result) · [Try an example](#try-an-example) · [Check published values](#check-published-values) · [Cite the project](#cite-the-project)

## Understand the result

Imagine placing the two models of one person on the same floor and superimposing them. How far apart are the matching points on their surfaces? We measured those gaps using the root mean square (RMS) distance.

The **3.27 mm** in Table 3 is the increase in average disagreement when we changed the fitting method. It tells us how the two reconstructions compare with each other. It cannot tell us which one is closer to the person's physical measurements.

[Open Table 3 as plain text](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/raw/v0.4.0/releases/v0.3.1/table_rows.csv) and search for `T-expanded-1-03`. The first comparison is `3.27 [2.51, 4.15]` mm. The two preceding rows give the surface distances. [Explore the dataset on Hugging Face](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction).

### From scan to measurement

![From scan to measurement. Fit the SMPL-NICP and CAESAR-NICP registrations, move both models into the same arms-out pose, then compare measurements such as waist circumference and vertical extent.](docs/images/measurement.png)

The two paths, SMPL-NICP and CAESAR-NICP, use different ways of matching a body surface to a common set of points. Putting both models into the same pose lets us compare their shapes and measurements. The drawings are schematic.

## Try an example

**Start here if you want to run the code.** You'll need Python 3.11, one small ZIP and no extra packages. Three invented cases let you practise the calculation without any participant scans.

### 1. Get the example

Create a folder called `SomatoDemo`. Save [software_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/software_addendum.zip) there. Choose this named file from the [v0.4.0 release](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/tag/v0.4.0). The automatically generated source archives contain different files.

Open a terminal in `SomatoDemo`. On Windows, open the folder in File Explorer, type `powershell` in the address bar and press Enter. On macOS or Linux, open Terminal, type `cd `, drag the folder into the window and press Enter.

### 2. Check and extract the ZIP

Compare the full SHA-256 in your terminal with the row for that filename in [PAIR.csv](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/checksums/v0.4.0/PAIR.csv). Letter case does not matter. If a digest differs, stop and download the named asset again.

| System | Command in the download folder |
| --- | --- |
| Windows PowerShell | `Get-FileHash *.zip -Algorithm SHA256` |
| macOS | `shasum -a 256 *.zip` |
| Linux | `sha256sum *.zip` |

Keep the ZIP. Extract **all** its contents into a folder called `methods`. You should see `SomatoDemo/methods/somato_methods.py`.

### 3. Run the example

Stay in `SomatoDemo`, one level above `methods`. First check which Python version you have.

```shell
python --version
```

Look for Python 3.11.x. If your system uses a different launcher, replace `python` with `py -3.11` on Windows or `python3.11` on macOS or Linux. Then run the example.

```shell
python -I -B -S methods/somato_methods.py fixture 3
```

### 4. Read your result

Look for these two fields in the output.

| Field | Expected value | Meaning |
| --- | --- | --- |
| `origin` | `invented` | Three fictional cases |
| `pair.floor_rms.NINE-SCALE` | `2.000000000` | Average disagreement increased by 2 mm |

`NINE` adjusts body regions separately. `SCALE` changes the whole body by a single factor. The example uses different inputs from the study, so **+2 mm** is the expected result here.

<details>
<summary><strong>Trouble running the example?</strong></summary>

- **Python cannot find the file.** Check that you opened the terminal in `SomatoDemo`. If extraction created an extra folder inside `methods`, move the entire set of extracted files up one level.
- **An invented input is missing.** Extract the whole software ZIP again into a new, empty folder. Keep the JSON files beside the script.
- **The numbers look unfamiliar.** Check for `"table": "3"` and `"origin": "invented"`. The example prints several measurements together.

</details>

## Check published values

![Run an example with invented cases, look up published estimates or check arithmetic. Repeating the participant analysis requires restricted data, code and resampling records.](docs/images/reproducibility.png)

Choose how far you want to go. The next two steps use only the Python standard library. Keep working in `SomatoDemo`.

### 1. Check the arithmetic

Download [SomatoAnthropy_Aggregates.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.3.1.post1/SomatoAnthropy_Aggregates.zip) into `SomatoDemo`. Check its digest using the same command as above. Keep the original filename and **leave the ZIP closed**. The aggregate data are v0.3.1 and the example code is v0.4.0.

```shell
python -I -B -S methods/somato_methods.py aggregate 3 --data SomatoAnthropy_Aggregates.zip
```

Look for **`"passed": true`**. This checks 14 calculations against 28 targets. One comparison uses the published rounded means, **6.694 − 3.425 = 3.269 mm**. The printed estimate is **3.27 mm**. The two series have distinct intervals.

### 2. Look up the printed result

Save [data_addendum.zip](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases/download/v0.4.0/data_addendum.zip) beside the other ZIPs. Check its digest and extract all its contents into `evidence`. Keep both `software_addendum.zip` and `SomatoAnthropy_Aggregates.zip` intact.

```text
SomatoDemo/
  software_addendum.zip
  SomatoAnthropy_Aggregates.zip
  data_addendum.zip
  methods/
    somato_methods.py
    ...other extracted files
  evidence/
    validate.py
    ...other extracted files
```

Run this as one line from `SomatoDemo`.

```shell
python -I -B -S evidence/validate.py --data SomatoAnthropy_Aggregates.zip --software software_addendum.zip --key PRINT-FSV-W8S-02323
```

Look for `destination` = `Table 3`, `n` = `146`, `estimate` = `3.27`, `lower` = `2.51` and `upper` = `4.15`. The command retrieves a published interval and a record of the independent checks. Recalculating that interval requires restricted observations and resampling information.

### 3. Try a different question

<details>
<summary><strong>What changed when regional adjustment started earlier?</strong></summary>

Run the invented Table 6 example first, then check arithmetic on the study averages.

```shell
python -I -B -S methods/somato_methods.py fixture 6
python -I -B -S methods/somato_methods.py aggregate 6 --data SomatoAnthropy_Aggregates.zip
```

The invented SMPL interaction is −3 mm. The aggregate command returns `"passed": true`. For the SMPL path, subtracting the SCALE change from the NINE change gives −6.266 mm from rounded means. The stored interaction is −6.265 mm. The 0.001 mm difference is consistent with rounding.

The study compared 20 people. Starting earlier also changed how many updates were active and how later samples were drawn, so the comparison cannot isolate timing alone.

</details>

## Further reading

| If you want to… | Start here |
| --- | --- |
| Find the evidence for Tables 3, 6 or 14 | [Data guide](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/evidence/v0.4.0/README.md) · [Worked calculations](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/methods/v0.4.0/README.md) |
| Install the optional v0.3.1.post1 reader | [Reader setup and numerical installation](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/README.md#original-reader-and-numerical-package) |
| Run the full tests or rebuild a distribution | [Tests and build instructions](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/README.md#check-the-implementation) |
| Understand which operations are possible | [Capabilities](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/docs/capabilities.csv) · [Access to licensed inputs](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/docs/acquisition.md) |
| Find older versions | [Release history](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/releases) · [Historical compatibility](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/README.md#access-and-history) |

Participant records, licensed meshes, ordered resamples and the SMPL-X fitter are outside these downloads. The public examples do not run a body fit.

## Cite the project

Vasileios Nikolaou, Daqing Chen and Perry Xiao. *SomatoAnthropy: Preservation of Digital Anthropometric Information in 3D Human Body Reconstruction.*

Cite [software v0.4.0](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/CITATION.cff) and [data companion v0.4.0](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/CITATION.cff), plus the versions you used of the reader (v0.3.1.post1) and aggregate data (v0.3.1).

MIT covers the designated project software. CC BY 4.0 covers the designated documentation, examples and summaries. Third-party data, models and other assets retain their own terms. Research clearance does not grant access to those inputs.

[Software terms](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/methods/v0.4.0/TERMS.md) · [Data terms](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/evidence/v0.4.0/TERMS.md) · [Software notices](https://github.com/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3D-Human-Body-Imaging-and-Reconstruction/blob/v0.4.0/NOTICE) · [Data licences](https://huggingface.co/datasets/Ghuile/SomatoAnthropy-Anthropometric-Information-Preservation-in-3DHumanBody-Imaging-and-Reconstruction/blob/v0.4.0/LICENSE_STATUS.md)
