# Training-window observations

**Class balance and activity.** 366 of 198,607 training rows are fraud. The busiest elapsed hour is 21. Review capacity depends on transaction volume. See figures/training_profile.png.

**Amount and outliers.** Median amount is 12.31 for fraud and 23.00 for legitimate rows. The distributions overlap. A value-only trigger would flag genuine activity. The box plot retains extreme values. No outliers were discarded.

**Anonymized signals.** The strongest absolute linear associations with the target are V17, V14, V12, V10. The heatmap depicts correlations, and the density panels compare both classes on a common horizontal scale. Extreme tails outside the central 99% are clipped for display only. Median differences are available in metrics/class_medians.csv. The PCA features cannot establish why a cardholder made a purchase.
