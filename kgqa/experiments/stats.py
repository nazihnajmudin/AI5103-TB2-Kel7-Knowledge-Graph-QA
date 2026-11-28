import numpy as np
from scipy import stats


def wilcoxon_test(a, b):
    """Paired Wilcoxon signed-rank test with the rank-biserial correlation as effect size."""
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    if len(a) == 0:
        return {"statistic": np.nan, "p": np.nan, "r": np.nan, "n": 0}

    # Non-zero Differences
    diff = np.round(a - b, 10)  # selisih sisa pembulatan float dianggap nol
    nonzero = diff[diff != 0]
    if len(nonzero) == 0:
        return {"statistic": 0.0, "p": 1.0, "r": 0.0, "n": 0}
    result = stats.wilcoxon(diff)

    # Rank-biserial Effect Size
    ranks = stats.rankdata(np.abs(nonzero))
    w_plus = ranks[nonzero > 0].sum()
    w_minus = ranks[nonzero < 0].sum()
    r = (w_plus - w_minus) / (w_plus + w_minus)
    return {"statistic": float(result.statistic), "p": float(result.pvalue), "r": float(r), "n": len(nonzero)}


def friedman_test(columns):
    """Friedman test over three or more paired columns."""
    columns = [np.array(c, dtype=float) for c in columns]
    if len(columns) < 3 or len(columns[0]) < 2:
        return {"statistic": np.nan, "p": np.nan}
    if all(np.array_equal(columns[0], c) for c in columns[1:]):
        return {"statistic": 0.0, "p": 1.0}
    result = stats.friedmanchisquare(*columns)
    return {"statistic": float(result.statistic), "p": float(result.pvalue)}


def holm(pvalues):
    """Holm step-down correction for a family of p-values, NaN stays NaN."""
    pvalues = np.array(pvalues, dtype=float)
    adjusted = np.full(len(pvalues), np.nan)
    valid = np.where(~np.isnan(pvalues))[0]
    order = valid[np.argsort(pvalues[valid])]
    m = len(valid)
    running_max = 0.0
    for rank, i in enumerate(order):
        value = min(1.0, (m - rank) * pvalues[i])
        running_max = max(running_max, value)
        adjusted[i] = running_max
    return adjusted.tolist()


def bootstrap_ci(values, n_resamples=2000, seed=42):
    """Percentile bootstrap 95% confidence interval of the mean."""
    values = np.array(values, dtype=float)
    if len(values) == 0:
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    means = [rng.choice(values, size=len(values), replace=True).mean() for _ in range(n_resamples)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
