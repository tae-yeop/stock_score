from typing import Iterable, List, Tuple, Dict
import math


def winsorize(values: Iterable[float], lower_pct: float = 0.01, upper_pct: float = 0.99) -> List[float]:
    """Winsorize the data at the given percentiles. Returns a new list.

    Args:
        values: iterable of numeric values (may contain None)
        lower_pct: lower percentile (0-1)
        upper_pct: upper percentile (0-1)
    """
    vals = [float(v) for v in values if v is not None and not math.isnan(v)]
    if not vals:
        return []
    vals_sorted = sorted(vals)
    n = len(vals_sorted)
    # use (n-1) * pct indexing so percentiles map to positions in [0..n-1]
    lo_idx = max(0, min(n - 1, int(math.floor(lower_pct * (n - 1)))))
    hi_idx = max(0, min(n - 1, int(upper_pct * (n - 1))))
    lo = vals_sorted[lo_idx]
    hi = vals_sorted[hi_idx]
    result = []
    for v in values:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            result.append(None)
        else:
            fv = float(v)
            if fv < lo:
                result.append(lo)
            elif fv > hi:
                result.append(hi)
            else:
                result.append(fv)
    return result


def zscore(values: Iterable[float]) -> List[float]:
    vals = [float(v) for v in values if v is not None and not math.isnan(v)]
    if not vals:
        return []
    mean = sum(vals) / len(vals)
    var = sum((x - mean) ** 2 for x in vals) / len(vals)
    sd = math.sqrt(var) if var > 0 else 0.0
    out = []
    for v in values:
        if v is None or (isinstance(v, float) and math.isnan(v)):
            out.append(None)
        else:
            if sd == 0:
                out.append(0.0)
            else:
                out.append((float(v) - mean) / sd)
    return out


def to_0_100_from_z(z_values: Iterable[float], clip_min: float = -3.0, clip_max: float = 3.0) -> List[float]:
    """Convert z-scores to 0-100 scale by clipping and linear mapping."""
    zs = [z for z in z_values if z is not None]
    if not zs:
        return []
    out = []
    for z in z_values:
        if z is None:
            out.append(None)
        else:
            zc = max(clip_min, min(clip_max, float(z)))
            scaled = (zc - clip_min) / (clip_max - clip_min) * 100.0
            out.append(scaled)
    return out


def bucket_average(scores: Dict[str, float]) -> float:
    """Compute the average of a dict of numeric bucket scores (ignore None)."""
    vals = [float(v) for v in scores.values() if v is not None]
    if not vals:
        return 0.0
    return sum(vals) / len(vals)


def top3_drivers(drivers: Dict[str, float]) -> List[Tuple[str, float]]:
    """Return top 3 drivers by absolute contribution (label, signed value)."""
    items = sorted(drivers.items(), key=lambda kv: abs(kv[1]), reverse=True)
    return items[:3]
