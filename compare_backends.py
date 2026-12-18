"""Compare three-terminal matrix extraction on the same node masks."""
import contextlib
import io
from statistics import median
import tempfile
from time import perf_counter
import warnings
import numpy as np
from electrostatics import extract

# Legacy backend opens backend.log on import. Keep it out of the checkout.
with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
    import backend

n = 121
x = np.linspace(0, 100e-6, n)
regions = [(slice(a, a+13), slice(48, 73)) for a in (24,54,84)]
metal = np.zeros((n,n), int)
metal[[0,-1],:] = 4
for i, (xs, ys) in enumerate(regions, 1):
    metal[ys, xs] = i


def legacy():
    solver = backend.LaplaceSolver(backend.CoordinateSystem(n,n,x[-1],x[-1],10e-6),3.9)
    solver.set_conductor_labels(regions)
    matrix = np.empty((3,3))
    for i, v in enumerate(np.eye(3)):
        solver.solve(v)
        matrix[:,i] = [solver._compute_charge(r) for r in regions]
    return matrix / solver.coord_system.length_scale


def current():
    return extract(x, x, metal, 3.9).capacitance[:3,:3]


with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
    warnings.filterwarnings("ignore", message="Grid resolution insufficient.*")
    reference, candidate = legacy(), current()
    times = {legacy:[],current:[]}
    for _ in range(5):
        for run in times:
            t = perf_counter()
            run()
            times[run].append(perf_counter()-t)

diff = np.max(abs(reference-candidate))/np.max(abs(reference))
print('Matrix difference / peak original entry:',diff)
for run in times:
    print(run.__name__,median(times[run]),'s',times[run])
print('Median runtime ratio', median(times[legacy])/median(times[current]))
