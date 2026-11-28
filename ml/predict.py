import argparse
import pandas as pd
from ml.common import *
from ml.inference import scores, categories, load


def main():
    parser = argparse.ArgumentParser(description="Score a CSV locally")
    parser.add_argument("input")
    parser.add_argument("output")
    args = parser.parse_args()
    d = pd.read_csv(args.input)
    ids = d.pop("transaction_id") if "transaction_id" in d else d.index + 1
    b = load()
    p = scores(b, d)
    pd.DataFrame(
        dict(
            transaction_id=ids,
            score=p * 100,
            risk=categories(p, b["limits"]),
            predicted=(p >= b["threshold"]).astype(int),
            model=b["version"],
        )
    ).to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
