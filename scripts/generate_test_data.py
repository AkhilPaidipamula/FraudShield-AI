"""Build curated demonstrations after freezing and evaluating the model."""

import pandas as pd
from ml.common import ROOT, FEATURES, SEED
from ml.inference import load, scores


def main():
    t = pd.read_csv(ROOT / "data/splits/test.csv")
    b = load()
    t["predicted"] = (scores(b, t[FEATURES]) >= b["threshold"]).astype(int)
    t["transaction_id"] = [f"HOLD-{n:06d}" for n in range(1, len(t) + 1)]
    dest = ROOT / "data/demo"

    def write(name, part):
        part[["transaction_id", *FEATURES]].to_csv(
            dest / "inputs" / f"{name}.csv", index=False
        )
        part[["transaction_id", "Class"]].to_csv(
            dest / "ground_truth" / f"{name}.csv", index=False
        )

    fraud = t[t.Class == 1]
    genuine = t[t.Class == 0]
    write("legitimate_test", genuine.sample(50, random_state=SEED))
    write("fraud_test", fraud.sample(min(20, len(fraud)), random_state=SEED))
    mixed = pd.concat(
        [genuine.sample(90, random_state=SEED), fraud.sample(10, random_state=SEED)]
    ).sample(frac=1, random_state=SEED)
    write("mixed_test", mixed)
    write("bulk_test", t.sample(10000, random_state=SEED))
    cases = {
        "correct_fraud": fraud[fraud.predicted == 1].head(1),
        "correct_legitimate": genuine[genuine.predicted == 0].head(1),
        "low_value_fraud": fraud.nsmallest(1, "Amount"),
        "high_value_legitimate": genuine.nlargest(1, "Amount"),
        "false_positive": genuine[genuine.predicted == 1].head(1),
        "false_negative": fraud[fraud.predicted == 0].head(1),
    }
    for name, part in cases.items():
        if len(part):
            write(name, part)
    write("single_transaction", fraud.head(1))
    one = mixed.iloc[:1][["transaction_id", *FEATURES]].copy()
    one.drop(columns="V3").to_csv(dest / "inputs/invalid_schema_test.csv", index=False)
    one.assign(V3=float("nan")).to_csv(
        dest / "inputs/missing_values_test.csv", index=False
    )
    one.assign(Amount="invalid").to_csv(
        dest / "inputs/incorrect_type_test.csv", index=False
    )
    (dest / "inputs/invalid_format_test.csv").write_text(
        '"unterminated csv', encoding="utf8"
    )


if __name__ == "__main__":
    main()
