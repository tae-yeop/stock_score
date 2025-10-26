import math

from app.score.engine import winsorize, zscore, to_0_100_from_z, bucket_average, top3_drivers


def test_winsorize_basic():
    data = [1, 2, 3, 100, None]
    w = winsorize(data, lower_pct=0.0, upper_pct=0.8)
    # upper 80% index falls before 100, so 100 should be clipped
    assert w[-1] is None
    assert w[3] <= 3


def test_zscore_and_scale():
    data = [10.0, 20.0, 30.0]
    zs = zscore(data)
    # mean ~20 -> z of middle ~0
    assert abs(zs[1]) < 1e-6
    scaled = to_0_100_from_z(zs, clip_min=-2, clip_max=2)
    assert 0.0 <= scaled[0] <= 100.0
    assert 0.0 <= scaled[1] <= 100.0
    assert 0.0 <= scaled[2] <= 100.0


def test_bucket_average_and_top3():
    scores = {"a": 80, "b": 60, "c": None, "d": 40}
    avg = bucket_average(scores)
    assert abs(avg - ((80 + 60 + 40) / 3)) < 1e-6
    drivers = {"rev": 10.0, "cost": -5.0, "growth": 3.0, "misc": 0.1}
    top = top3_drivers(drivers)
    assert len(top) == 3
    # first should be 'rev'
    assert top[0][0] == 'rev'
