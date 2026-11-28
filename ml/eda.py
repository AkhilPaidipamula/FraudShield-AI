import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import pandas as pd
from ml.common import *


def main():
    d = pd.read_csv(ROOT / "data/splits/train.csv")
    sns.set_theme(style="whitegrid", palette="colorblind")

    def finish(name):
        plt.tight_layout()
        plt.savefig(FIG / f"{name}.png", dpi=160, bbox_inches="tight")
        plt.close()

    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    ax = axes.flat[0]
    d.Class.value_counts().rename(index={0: "Legitimate", 1: "Fraud"}).plot.bar(
        ax=ax,
        rot=0,
        logy=True,
        title="Training class counts",
        ylabel="Transactions (log scale)",
    )
    a = d.assign(
        log_amount=np.log1p(d.Amount), label=d.Class.map({0: "Legitimate", 1: "Fraud"})
    )
    sns.histplot(
        data=a,
        x="log_amount",
        hue="label",
        stat="density",
        common_norm=False,
        element="step",
        bins=45,
        ax=axes.flat[1],
    )
    axes.flat[1].set(xlabel="log(1 + amount)", title="Amounts by recorded outcome")
    d.groupby((d.Time // 3600).astype(int)).size().plot(
        ax=axes.flat[2],
        xlabel="Elapsed hour",
        ylabel="Transactions",
        title="Activity across the training window",
    )
    sns.boxplot(data=a, x="label", y="log_amount", ax=axes.flat[3], fliersize=1)
    axes.flat[3].set(
        xlabel="", ylabel="log(1 + amount)", title="Value spread and outliers"
    )
    finish("training_profile")
    plt.figure(figsize=(12, 10))
    sns.heatmap(d.corr(), cmap="vlag", center=0, vmin=-1, vmax=1)
    plt.title("Training feature and label correlations")
    finish("correlations")
    fig, axes = plt.subplots(6, 5, figsize=(15, 14))
    for col, ax in zip(FEATURES, axes.flat):
        lo, hi = d[col].quantile([0.005, 0.995])
        bins = np.linspace(lo, hi, 32)
        for label, color in [(0, "#34629b"), (1, "#cb5943")]:
            ax.hist(
                d.loc[d.Class == label, col],
                bins=bins,
                density=True,
                histtype="step",
                color=color,
                label=["Legitimate", "Fraud"][label],
            )
        ax.set(xlabel=col, ylabel="Density")
    axes.flat[0].legend(fontsize=7)
    fig.suptitle("Feature distributions by class • central 99% of pooled values")
    finish("feature_distributions")
    med = d.groupby("Class")[FEATURES].median().T
    med.columns = ["legitimate_median", "fraud_median"]
    med.to_csv(MET / "class_medians.csv")
    corr = d.corr().Class.drop("Class").abs().nlargest(4)
    (ROOT / "reports/eda_report.md").write_text(
        f"""# Training-window observations

**Class balance and activity.** {int(d.Class.sum())} of {len(d):,} training rows are fraud. The busiest elapsed hour is {int((d.Time // 3600).value_counts().idxmax())}. Review capacity depends on transaction volume. See figures/training_profile.png.

**Amount and outliers.** Median amount is {med.loc["Amount", "fraud_median"]:.2f} for fraud and {med.loc["Amount", "legitimate_median"]:.2f} for legitimate rows. The distributions overlap. A value-only trigger would flag genuine activity. The box plot retains extreme values. No outliers were discarded.

**Anonymized signals.** The strongest absolute linear associations with the target are {", ".join(corr.index)}. The heatmap depicts correlations, and the density panels compare both classes on a common horizontal scale. Extreme tails outside the central 99% are clipped for display only. Median differences are available in metrics/class_medians.csv. The PCA features cannot establish why a cardholder made a purchase.
""",
        encoding="utf8",
    )


if __name__ == "__main__":
    main()
