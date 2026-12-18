import numpy as np
import pytest
from scipy.constants import epsilon_0

from electrostatics import extract


def plates():
    x = np.array([0, 1, 2, 7, 10])*1e-6
    y = np.array([0, .5, 1, 2, 4])*1e-6
    labels = np.zeros((len(y), len(x)), int)
    labels[0], labels[-1] = 1, 2
    return x, y, labels


def test_uniform_analytic():
    x, y, labels = plates()
    model = extract(x, y, labels, 3.9)
    expected = 3.9*epsilon_0*x[-1]/y[-1]
    np.testing.assert_allclose(model.charge([1, 0]), [expected, -expected], rtol=1e-12)
    np.testing.assert_allclose(model.potential([0, 1])[:, 2], y/y[-1], atol=1e-13)


def test_series_dielectric():
    x, y, labels = plates()
    material = np.ones((4, 4))
    material[2:] = 4
    model = extract(x, y, labels, material)
    expected = epsilon_0*10/(1+3/4)
    np.testing.assert_allclose(model.capacitance[0,0], expected, rtol=1e-12)


def test_parallel_dielectric():
    x, y, labels = plates()
    material = np.ones((4,4))
    material[:,2:] = 4
    model = extract(x, y, labels, material)
    np.testing.assert_allclose(model.capacitance[0,0], epsilon_0*(2+8*4)/4, rtol=1e-12)


def test_matrix_properties():
    x, y, labels = plates()
    labels[2, 2] = 3
    model = extract(x, y, labels)
    c = model.capacitance
    np.testing.assert_allclose(c, c.T, atol=1e-23)
    np.testing.assert_allclose(c.sum(axis=0), 0, atol=1e-23)
    assert np.linalg.eigvalsh(c).min() > -1e-23
    assert np.max(c[~np.eye(3, dtype=bool)]) < 0
    np.testing.assert_allclose(model.potential([1,1,1]), 1, atol=1e-13)
    np.testing.assert_allclose(extract(x*1e3,y*1e3,labels).capacitance,c,rtol=1e-12)


@pytest.mark.parametrize("bad", [0, -1, np.nan, np.inf, np.ones((5,5))])
def test_invalid_dielectric(bad):
    with pytest.raises(ValueError):
        extract(*plates(),bad)


def test_invalid_axis_and_terminals():
    x,y,m = plates()
    with pytest.raises(ValueError):
        extract(x[::-1],y,m)
    with pytest.raises(ValueError):
        extract(x,y,2*m)
