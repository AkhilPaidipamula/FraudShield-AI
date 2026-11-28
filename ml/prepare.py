import hashlib
import numpy as np
import pandas as pd
from ml.common import *


def main():
    path = ROOT / "data/raw/creditcard.csv"
    d = pd.read_csv(path)
    validate(d.drop(columns="Class"))
    assert set(d.Class) == {0, 1}
    z = d.drop_duplicates().sort_values("Time", kind="stable")
    if z.duplicated(FEATURES).any():
        raise ValueError("Conflicting labels found for identical features")
    t1, t2 = z.Time.iloc[[int(len(z) * 0.7), int(len(z) * 0.85)]]
    pieces = {
        "train": z[z.Time < t1],
        "validation": z[z.Time.between(t1, t2, inclusive="left")],
        "test": z[z.Time >= t2],
    }
    profile = []
    for name, part in pieces.items():
        assert part.Class.nunique() == 2
        part.to_csv(ROOT / f"data/splits/{name}.csv", index=False)
        profile.append(
            dict(
                partition=name,
                rows=len(part),
                frauds=int(part.Class.sum()),
                time_min=int(part.Time.min()),
                time_max=int(part.Time.max()),
            )
        )
    stats = dict(
        rows=len(d),
        columns=len(d.columns),
        frauds=int(d.Class.sum()),
        legitimate=int((d.Class == 0).sum()),
        fraud_pct=d.Class.mean() * 100,
        duplicate_rows=int(d.duplicated().sum()),
        missing_cells=int(d.isna().sum().sum()),
        invalid_values=0,
        sha256=hashlib.file_digest(path.open("rb"), "sha256").hexdigest(),
        splits=profile,
    )
    save(MET / "data_quality.json", stats)
    d.describe().T.assign(dtype=d.dtypes.astype(str)).to_csv(MET / "raw_columns.csv")
    (ROOT / "reports/data_quality_report.md").write_text(
        f"""# Dataset audit

The supplied file contains {len(d):,} transactions and {len(FEATURES)} numerical inputs. Class is the binary target. Fraud represents {stats["fraud_pct"]:.4f}% of rows. There are no missing or infinite cells, negative amounts or negative times. Raw amount ranges from {d.Amount.min():,.2f} to {d.Amount.max():,.2f}, with median {d.Amount.median():,.2f}.

The modeling copy drops {stats["duplicate_rows"]:,} repeated rows. Identical feature vectors with conflicting labels would halt the pipeline. All rows sharing a timestamp stay in one partition. Absolute source times identify the two-day observation window, so model performance on future periods needs fresh labels.

{pd.DataFrame(profile).to_markdown(index=False)}

Only the training partition informs exploratory figures, scaling and resampling. Class and demonstration IDs are excluded from the input contract. Labels are used for split counts as a feasibility check. Full column types and descriptive statistics are in metrics/raw_columns.csv. SHA-256: {stats["sha256"]}.
""",
        encoding="utf8",
    )
    print(profile, flush=True)


if __name__ == "__main__":
    main()
