"""Create and execute seven reproducible companion analyses against completed training outputs."""

from pathlib import Path
import nbformat as nb
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from ml.common import ROOT

common = """from pathlib import Path
import sys
ROOT = Path.cwd()
if ROOT.name == 'notebooks': ROOT = ROOT.parent
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd
from IPython.display import display, Image
from ml.common import ART, FIG, MET, FEATURES, read
from ml.inference import load, scores
def chart(name):
    display(Image(filename=str(FIG / name), width=820))
"""
chapters = [
    (
        "01_data_understanding",
        "Source audit",
        "Validate counts, column types and strict time separation.",
        [
            """d = pd.read_csv(ROOT/'data/raw/creditcard.csv')
display(d.describe().T)
display(d.Class.value_counts().rename('transactions'))
print('Duplicates:', d.duplicated().sum(), 'Missing cells:', d.isna().sum().sum())
display(pd.DataFrame(read(MET/'data_quality.json')['splits']))"""
        ],
    ),
    (
        "02_exploratory_analysis",
        "Exploring the training window",
        "Compare transaction sizes and anonymous signals among genuine and fraudulent rows.",
        [
            """d = pd.read_csv(ROOT/'data/splits/train.csv')
display(d.groupby('Class').Amount.agg(['count','median','mean','max']))
display(d[FEATURES].corrwith(d.Class).sort_values().head(8))
chart('training_profile.png')""",
            """chart('correlations.png')
chart('feature_distributions.png')
print((ROOT/'reports/eda_report.md').read_text())""",
        ],
    ),
    (
        "03_preprocessing",
        "Inspecting the transformation",
        "Reconstruct the first training row with the fitted scaler. Check how feature selection changed validation performance.",
        [
            """d = pd.read_csv(ROOT/'data/splits/train.csv', nrows=10)
scaler = load()['pipeline'].named_steps['scale']
scaled = scaler.transform(d[FEATURES])
np.testing.assert_allclose(scaler.inverse_transform(scaled), d[FEATURES], atol=1e-10)
display(pd.DataFrame({'raw':d.loc[0,FEATURES], 'standardized':scaled[0]}))
display(pd.read_csv(MET/'comparison.csv').query("model in ['Logistic regression','Top 15 feature ablation']")[['model','average_precision','recall']])"""
        ],
    ),
    (
        "04_model_training",
        "Training experiment review",
        "Inspect all fitted model families and imbalance strategies. ml/train.py reproduces the fits and MLflow records.",
        [
            """results = pd.read_csv(MET/'comparison.csv')
display(results[['model','train_seconds','average_precision','precision','recall','fp','fn']])
chart('comparison.png')"""
        ],
    ),
    (
        "05_hyperparameter_tuning",
        "Forward validation search",
        "Inspect the search trials and fold-to-fold changes for each tree ensemble.",
        [
            """trials = pd.DataFrame(read(MET/'tuning.json'))
display(trials)
display(trials.loc[trials.groupby('model').mean_ap.idxmax(), ['model','parameters','mean_ap']])
print('Threshold policy:', read(ART/'decision_threshold.json'))"""
        ],
    ),
    (
        "06_model_evaluation",
        "Final chronological holdout",
        "Recalculate all four confusion matrix cells with the saved model and check them against the frozen results.",
        [
            """from sklearn.metrics import confusion_matrix, average_precision_score
d = pd.read_csv(ROOT/'data/splits/test.csv')
b = load()
p = scores(b, d[FEATURES])
counts = confusion_matrix(d.Class, p >= b['threshold']).ravel()
ref = read(ART/'model_metrics.json')
assert counts.tolist() == [ref[k] for k in ('tn','fp','fn','tp')]
print('TN, FP, FN, TP:', counts, 'Average precision:', average_precision_score(d.Class,p))
chart('test_performance.png')"""
        ],
    ),
    (
        "07_explainable_ai",
        "Explaining an individual score",
        "Inspect signed SHAP values on a real demonstration row. Contributions refer to the underlying classifier before sigmoid calibration.",
        [
            """from ml.inference import explain
d = pd.read_csv(ROOT/'data/demo/inputs/single_transaction.csv')[FEATURES]
ex = explain(load(),d)
s = pd.Series(ex.values[0],index=FEATURES)
display(s.loc[s.abs().nlargest(8).index].rename('SHAP contribution'))
print('Base output:', ex.base_values[0], 'Reconstructed output:', ex.base_values[0]+s.sum())
chart('shap_beeswarm.png')
chart('shap_waterfall.png')"""
        ],
    ),
]


def main():
    for name, title, desc, cells in chapters:
        book = nb.v4.new_notebook(
            cells=[
                nb.v4.new_markdown_cell(f"# {title}\n\n{desc}"),
                nb.v4.new_code_cell(common),
                *[nb.v4.new_code_cell(c) for c in cells],
            ]
        )
        shell = InteractiveShell.instance()
        shell.run_line_magic("reset", "-f")
        for count, cell in enumerate(book.cells[1:], 1):
            with capture_output() as out:
                result = shell.run_cell(cell.source)
            result.raise_error()
            cell.execution_count = count
            cell.outputs = [
                nb.v4.new_output("display_data", data=o.data, metadata=o.metadata or {})
                for o in out.outputs
            ]
            if out.stdout:
                cell.outputs.append(
                    nb.v4.new_output("stream", name="stdout", text=out.stdout)
                )
        book.metadata.kernelspec = {
            "name": "python3",
            "display_name": "Python 3",
            "language": "python",
        }
        nb.write(book, ROOT / "notebooks" / f"{name}.ipynb")
        print(name, flush=True)


if __name__ == "__main__":
    main()
