"""Offline pull-request checks with a temporary, invented software/data binding."""
import csv
import io
import json
import zipfile

import pytest

from somatoanthropy.revision import reader, reference


def invented():
    records = {
        "results": dict(result_id="demo", experiment="fixture", version="toy",
                        cohort="artificial", n="0", intended="0", metric="surface",
                        level="technical", unit="mm", estimate="3", lower="2", upper="4",
                        display="demo", contrast="difference", reference="toy", role="test"),
        "table_rows": dict(result_id="header", display="demo", block="1", row="0",
                           role="header", cells='["Fixture"]'),
        "displays": dict(display="demo", kind="table"),
        "display_rows": dict(display="demo", row_id="r1", result_id="demo", role="test", order="1"),
        "effects": dict(example="case", first="1", second="2", delta="1", eligible="true"),
        "provenance": dict(example="case"),
        "methods": dict(method="toy"),
        "coverage": dict(method="toy", display="demo"),
        "series": dict(series_id="toy", series="Invention", evidence="test"),
        "result_index": dict(key="demo", unit="mm", estimate="3", lower="2", upper="4",
                             display="demo", n="0", cohort="artificial", series="Invention",
                             reader_action="lookup", source_key="demo", source_member="results.csv",
                             source_column="estimate,lower,upper", paired_series_key=""),
        "lineage": dict(key="demo", series_id="toy", storage="results.csv", record="demo",
                        fields="estimate,lower,upper", checker="0.3.1", status="aggregate",
                        replay="lookup"),
    }
    tables = {}
    files = {}
    for name, row in records.items():
        columns = reference.COLUMNS[name].split() if name in reference.COLUMNS else list(row)
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, columns)
        writer.writeheader()
        writer.writerow(row)
        if name == "display_rows":
            writer.writerow(dict(row, row_id="r2", result_id="header", role="header", order="2"))
        tables[name] = dict(columns=columns, rows=2 if name == "display_rows" else 1)
        files[name + ".csv"] = output.getvalue().encode()
    schema = dict(version="0.3.1", tables=tables, encoding="utf-8", delimiter=",")
    files["schema.json"] = json.dumps(schema).encode()
    return files


def test_fixture_pair(tmp_path):
    files = invented()
    archive = tmp_path / "fixture.zip"
    with zipfile.ZipFile(archive, "x") as bundle:
        for member, content in sorted(files.items()):
            bundle.writestr(member, content)
    spec = {
        "archive": archive.name, "bytes": archive.stat().st_size,
        "sha256": reader.sha(archive.read_bytes()),
        "members": {k: dict(bytes=len(v), sha256=reader.sha(v)) for k, v in files.items()},
    }
    data = reference.Dataset(reader._authenticated(archive, spec))
    assert data.lineage("demo")["series"]["series_id"] == "toy"
    assert data.lineage("demo")["record"]["estimate"] == "3"
    with pytest.raises(ValueError, match="unrecognised or modified release"):
        reader.authenticated(archive)
    archive.write_bytes(archive.read_bytes() + b"!")
    with pytest.raises(ValueError, match="unrecognised or modified release"):
        reader._authenticated(archive, spec)


@pytest.mark.parametrize("name,old,new,reason", [
    ("schema.json", b"0.3.1", b"0.3.9", "Wrong aggregate version"),
    ("lineage.csv", b",toy,", b",unknown,", "Disconnected series"),
    ("lineage.csv", b"results.csv,demo", b"results.csv,absent", "Broken source link"),
    ("result_index.csv", b",3,2,4,", b",3,2,5,", "Scalar disagrees with claim"),
])
def test_bad_fixture(name, old, new, reason):
    files = invented()
    assert files[name].count(old) == 1
    files[name] = files[name].replace(old, new)
    with pytest.raises(ValueError, match=reason):
        reference.Dataset(files)


@pytest.mark.parametrize("text", ["-3.00 [2, 4]", "13.00 [2, 4]", "3.00 [2, 5]", "3.0 [2, 4]"])
def test_display_precision_and_sign(text):
    claim = dict(estimate="3.00", lower="2", upper="4")
    reference._match_cell("+3.00[2,4]", claim)
    reference._match_cell("+3.00[2,4]", dict(claim, estimate="+3.00"))
    with pytest.raises(ValueError, match="Cell disagrees with claim"):
        reference._match_cell(text, claim)
