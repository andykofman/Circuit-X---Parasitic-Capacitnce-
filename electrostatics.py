"""Conservative 2-D electrostatics on a rectangular, possibly graded mesh.

Coordinates are in metres. Arrays use [y, x] order. Each dielectric cell
contributes half of its width to each parallel edge of the dual mesh.
Unlabelled outer faces are insulating. Label grounded metal explicitly.
"""
from dataclasses import dataclass

import numpy as np
from scipy.constants import epsilon_0
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import splu


@dataclass
class Extraction:
    capacitance: np.ndarray  # Maxwell matrix, F/m, including ground
    basis: np.ndarray  # (ny, nx, terminal count), volts for unit excitations

    def potential(self, volts):
        return self.basis @ np.asarray(volts, dtype=float)

    def charge(self, volts):
        return self.capacitance @ np.asarray(volts, dtype=float)  # C/m


def extract(x, y, metal, eps_r=1.0):
    """Solve all terminal excitations using a single sparse factorization.

    metal is a node map with free nodes 0 and terminals 1..N. eps_r is
    scalar or cell-centred (ny-1, nx-1). Disconnected regions sharing the
    same positive label are electrically connected.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    for axis in (x, y):
        if (axis.ndim != 1 or axis.size < 2 or not np.isfinite(axis).all()
                or np.any(np.diff(axis) <= 0)):
            raise ValueError("Axes must be finite, strictly increasing 1-D arrays")
    dx, dy = np.diff(x), np.diff(y)
    labels = np.asarray(metal)
    if labels.shape != (y.size, x.size) or labels.dtype.kind not in "iu":
        raise ValueError("Expected integer labels at each node, indexed [y, x]")
    ids = np.unique(labels[labels > 0])
    if (len(ids) < 2 or np.any(labels < 0)
            or not np.array_equal(ids, np.arange(1, len(ids)+1))):
        raise ValueError("Provide at least two contiguous terminal IDs starting at 1")
    eps = np.asarray(eps_r, float)
    if (eps.shape not in ((), (dy.size, dx.size)) or
            not np.isfinite(eps).all() or np.any(eps <= 0)):
        raise ValueError("Expected positive, finite cell permittivities")
    # Work in relative units through the solve, then convert to SI.
    wx = 0.5 * eps * dy[:, None] / dx
    wy = 0.5 * eps * dx / dy[:, None]
    gx = np.pad(wx, ((1, 0), (0, 0))) + np.pad(wx, ((0, 1), (0, 0)))
    gy = np.pad(wy, ((0, 0), (1, 0))) + np.pad(wy, ((0, 0), (0, 1)))
    node = np.arange(labels.size).reshape(labels.shape)
    src = np.r_[node[:, :-1].ravel(), node[:-1, :].ravel()]
    dst = np.r_[node[:, 1:].ravel(), node[1:, :].ravel()]
    g = np.r_[gx.ravel(), gy.ravel()]
    lap = coo_matrix((np.r_[g, g, -g, -g],
                      (np.r_[src, dst, src, dst], np.r_[src, dst, dst, src])),
                     shape=(node.size, node.size)).tocsr()
    flat = labels.ravel()
    fixed = np.flatnonzero(flat)
    free = np.flatnonzero(flat == 0)
    terminals = csr_matrix((np.ones(fixed.size), (fixed, flat[fixed]-1)),
                           shape=(flat.size, len(ids)))
    basis = terminals.toarray()
    if free.size:
        rows = lap[free]
        factor = splu(rows[:, free].tocsc())
        basis[free] = factor.solve(-(rows @ terminals).toarray())
    # Integrate the same face fluxes used by the solve, including returns.
    matrix = epsilon_0 * (terminals.T @ (lap @ basis))
    return Extraction(matrix, basis.reshape(*labels.shape, len(ids)))
