"""Build display coordinates from the verified trace. Never decimate the cursor."""
import math

import numpy as np


def _envelope(t, y, width):
    """Keep both extrema of each occupied screen column in recorded time order."""
    if len(t) <= 2 * width:
        return slice(None)
    columns = np.minimum((t * (width / t[-1])).astype(np.intp), width - 1)
    start = np.r_[0, np.flatnonzero(np.diff(columns)) + 1]
    # Use the first occurrence of each extremum, even on a long flat hold.
    boundaries = np.r_[start, len(t)]
    indices = np.arange(len(t))
    def first(reduce):
        levels = np.repeat(reduce.reduceat(y, start), np.diff(boundaries))
        return np.minimum.reduceat(np.where(y == levels, indices, len(t)), start)
    return np.unique(np.r_[0, first(np.minimum), first(np.maximum), len(t) - 1])


def plot_samples(trace, channel, width):
    """Return normalised time, physical ordinate pairs and labelled axis limits."""
    column, factor = {"z": (1, 1), "q": (2, 1), "speed": (3, 1000), "rpm": (5, 1)}[channel]
    t, y = trace[:, 0], trace[:, column] * factor
    low, high = float(y.min()), float(y.max())
    span = high - low
    if not span:
        low -= 1
        high += 1
        span = 2
    # Select roughly four intervals, keeping a true zero baseline for outlet flow.
    base = 10.0 ** math.floor(math.log10(span / 4))
    step = min((base * n for n in (1, 2, 2.5, 5, 10)), key=lambda v: abs(span / v - 4))
    bottom, top = math.floor(low / step), math.ceil(high / step)
    keep = _envelope(t, y, min(8192, max(1, width)))
    points = np.column_stack((t[keep] / t[-1], y[keep])).ravel().tolist()
    return dict(xy=points, ticks=[i * step for i in range(bottom, top + 1)],
                lo=bottom * step, hi=top * step, step=step)
