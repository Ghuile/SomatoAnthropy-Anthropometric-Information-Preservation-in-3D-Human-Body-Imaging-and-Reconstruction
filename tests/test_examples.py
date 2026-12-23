def test_examples():
    """Invented operation tests. No study measurements or real identifiers."""
    import runpy
    from fractions import Fraction as F
    from itertools import combinations
    from pathlib import Path

    lib = runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "src/somatoanthropy/revision/comparisons.py")
    )
    compute = lib["compute"]
    checks = []

    def verify(name, condition):
        if not condition:
            raise ValueError(name)
        checks.append(name)

    def rejects(name, doc, reason):
        try:
            compute(doc)
        except ValueError as exc:
            verify(name, str(exc) == reason)
        else:
            raise ValueError(name)

    arms = dict(
        origin="invented",
        operation="arms",
        endpoint="surface",
        unit="mm",
        groups=[
            [dict(path="SMPL", nine="1.0", scale="2.0")],
            [dict(path="SMPL", nine="4.0", scale="4.0")],
        ],
    )
    verify("matched decrease", compute(arms)["SMPL"]["person"] == F(-1, 2))
    verify("extent", compute(dict(arms, endpoint="extent_mae"))["SMPL"]["person"] == F(-1, 2))
    verify(
        "paired floor",
        compute(dict(arms, endpoint="floor_rms", groups=[dict(nine="3", scale="2")]))["paired"][
            "person"
        ]
        == 1,
    )
    changed = dict(arms, groups=[arms["groups"][0], [dict(path="SMPL", nine="6", scale="4")]])
    verify("change of two in one term", compute(changed)["SMPL"]["person"] == F(1, 2))
    rejects("wrong unit", dict(arms, unit="cm"), "wrong endpoint unit")
    rejects("duplicate", dict(arms, groups=[arms["groups"][0] * 2]), "duplicate path in group")
    rejects(
        "unequal support",
        dict(arms, groups=[arms["groups"][0], [dict(path="CAESAR", nine="6", scale="4")]]),
        "unequal path support",
    )
    rejects(
        "null",
        dict(arms, groups=[[dict(path="SMPL", nine=None, scale="4")]]),
        "length must be a nonnegative decimal string",
    )
    rejects("empty", dict(arms, groups=[]), "empty or invalid array")
    rejects("wrong origin", dict(arms, origin="empirical"), "no empirical edition is supplied")

    # At a source value of 10 the contrast is +2. At 12 it is -2.
    a = dict(path="SMPL", source0="12", source3="10", p0="10", p3="10", offset="12")
    b = dict(a, path="CAESAR")
    waist = dict(
        origin="invented",
        operation="waist",
        unit="cm",
        state="canonical",
        mode="complete",
        groups=[
            [dict(a, strict="12"), dict(b, strict="11")],
            [dict(a, source3="12", strict=None), dict(b, source3="12", strict="12")],
        ],
    )
    w = compute(waist)
    verify("full zero", w["F3"]["person"] == 0)
    verify("sample selection", w["selection"] == 2 and w["matched_F3"]["people"] == 1)
    verify("rule on matched", w["rule"] == -3 and w["matched_strict"]["person"] == -1)
    verify("source correction", w["F0"]["person"] == w["F2"]["person"] == -2)
    verify("canonical", w["F1"] == w["F3"])
    none = compute(dict(waist, groups=waist["groups"][1:]))
    verify("no strict support", none["rule"] is None and none["matched_F3"]["people"] == 0)
    rejects("missing pair", dict(waist, groups=[waist["groups"][0][:1]]), "both paths required")
    fit = compute(dict(waist, state="fitted", mode="distinct", groups=[[dict(a, p3="12")]]))
    verify("body correction", [fit[f"F{i}"]["person"] for i in range(4)] == [-2, 2, 0, 0])

    # One double and two single groups yield opposite weighted signs.
    d = dict(
        waist,
        mode="distinct",
        groups=[[a, b], [dict(a, source3="11.75")], [dict(b, source3="11.75")]],
    )
    m = compute(d)["F3"]
    verify("person before pooling", m["people"] == 3 and m["person"] == F(-1, 3))
    verify("observation pooling", m["observations"] == 4 and m["observation"] == F(1, 4))
    verify("reversal", m["reversals"] == 2 and m["deletions"] == 3 and m["deletion_zeros"] == 0)
    verify("one group", compute(dict(d, groups=[[a]]))["F3"]["deletions"] == 0)
    rejects(
        "changing fixed canonical body",
        dict(d, groups=[[dict(a, p3="11")]]),
        "canonical site must be fixed",
    )

    pairs = [dict(i=i, j=j, fitted="1.5", t90="3") for i, j in combinations(range(6), 2)]
    other = [dict(item, fitted="4") for item in pairs]
    rep = dict(
        origin="invented", operation="repeats", unit="cm", frame="floor", groups=[pairs, other]
    )
    verify("nested medians", compute(rep)["median_change"] == F(1, 4))
    rejects("missing repeat", dict(rep, groups=[pairs[1:]]), "incomplete repeated support")
    rejects("reused pair", dict(rep, groups=[pairs + pairs[:1]]), "duplicate repeat pair")
    # Equal measurements can describe different comparisons.
    labelled = lib["labelled"]
    for doc, key, alternate in (
        (arms, "endpoint", "extent_mae"),
        (waist, "state", "fitted"),
        (rep, "frame", "centred"),
    ):
        first, second = labelled(doc), labelled({**doc, key: alternate})
        verify(
            key,
            first[key] == doc[key]
            and second[key] == alternate
            and first["result"] == second["result"],
        )
    distinct = labelled(dict(waist, mode="distinct", groups=[[a, b]]))
    verify(
        "waist support",
        distinct["mode"] == "distinct"
        and labelled(waist)["mode"] == "complete"
        and set(distinct) == {"operation", "unit", "state", "mode", "result"},
    )

    tiny = dict(nine="0.00000000000000000001", scale="0")
    floor = dict(arms, endpoint="floor_rms", groups=[tiny])
    one = compute(floor)["paired"]
    tie = compute(dict(floor, groups=[dict(nine="0", scale="0")]))["paired"]
    verify(
        "rounded zero",
        lib["decimal"](one["person"]) == lib["decimal"](tie["person"])
        and one["person_sign"] == 1
        and tie["person_sign"] == 0
        and one["deletion_min_sign"] is None,
    )
    two = compute(dict(floor, groups=[tiny, dict(nine="0", scale="0.00000000000000000002")]))[
        "paired"
    ]
    verify(
        "opposite tiny changes",
        two["person_sign"] == two["deletion_min_sign"] == -1
        and two["deletion_max_sign"] == 1
        and two["reversals"] == 1
        and two["deletion_zeros"] == 0,
    )
    print(f"Verified {len(checks)} invented paired, waist and repeat checks.")


def test_invented():
    """Invented checks. Run with python -I -B invented.py."""
    import runpy
    from pathlib import Path

    directory = Path(__file__).resolve().parents[1] / "src/somatoanthropy/revision"
    m = runpy.run_path(str(directory / "operations.py"))
    passed = []

    def verify(name, condition):
        if not condition:
            raise ValueError(name)
        passed.append(name)

    def rejects(name, reason, fn, *args):
        try:
            fn(*args)
        except ValueError as exc:
            verify(name, str(exc) == reason)
        else:
            raise ValueError(name)

    def rows(*values):
        return list(enumerate(values))

    a, b = rows(1, 10, 20), rows(11, 11, 23)
    verify("conversion", m["convert"](13, "cm", "mm") == 130)
    verify("reverse conversion", m["convert"](20, "mm", "cm") == 2)
    rejects("unknown unit", "unit", m["convert"], 2, "px", "mm")
    verify("paired median", m["paired_median"](a, b) == -3)
    verify("comparator reversal", m["paired_median"](b, a) == 3)
    verify("matching", m["contrast"](a, b[::-1])[2] == -3)
    rejects("reuse", "reused key", m["contrast"], a + a[:1], b)
    rejects("mismatch", "different support", m["contrast"], a, b[:1])
    verify("no invented zero", m["paired_median"]([], []) is None)
    verify("person clusters", len(m["cluster_people"]([(1, 1), (2, 3), (1, 2)])) == 2)
    verify(
        "permissions", list(m["MASKS"].values()) == [(False, 0), (True, 0), (False, 9), (True, 9)]
    )
    verify(
        "interaction",
        m["interaction"](rows(4), rows(7), rows(5), rows(13))[0] == (13 - 5) - (7 - 4),
    )
    verify("one-pass cells", m["interaction"](*(enumerate([v]) for v in (4, 7, 5, 13))) == {0: 5})
    rejects("factorial support", "factorial support", m["interaction"], a, b, a, b[:-1])
    t, c, d = m["squared_rms_parts"]([(1, 2, 3), (3, 2, 3)])
    verify("squared RMS", t == c + d and c == 1 and d == 17)
    verify("translation", m["squared_rms_parts"]([(0, 0, 5)] * 2) == (25, 0, 25))
    verify(
        "rank and span",
        sorted(range(3), key=[8, 2, 5].__getitem__) == sorted(range(3), key=[4, 2, 3].__getitem__)
        and 4 - 2 < 8 - 2,
    )
    direct = m["strict_direct"]
    verify("direct", direct(7, True, False, False) == 7)
    verify("fallback", direct(7, True, True, False) is None)
    verify("ambiguous", direct(7, True, False, True) is None)
    verify("missing contour", direct(7, False, False, False) is None)
    x, y = m["substitution"](10, 5, 12, 6)
    verify("cancellation", sum(x) == sum(y) == 0 and x != y)
    rejects("zero waist", "positive lengths required", m["component"], 10, 0)
    s, t = m["winners"]({"a": 1, "b": 1}), m["winners"]({"a": 1, "b": 2})
    verify("policy versus set", "a" in s & t and s != t)
    print(len(passed), "invented checks passed")
