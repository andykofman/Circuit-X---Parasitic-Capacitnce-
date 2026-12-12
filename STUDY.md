# From conductor spacing to a floating node

This December 2026 experiment extends the original graduation project with a separate headless solver. It uses synthetic geometry and public code. The original PyQt application and its units remain unchanged.

![Potential with a grounded guard](study/gap-12-guard.png)

## Reproduce

Use Python 3.11+ in a fresh environment. The legacy GUI dependencies are unnecessary here.

```sh
python -m pip install -r requirements-study.txt
python -m pytest -q test_electrostatics.py
python field_study.py
OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg python compare_backends.py
git clone https://github.com/andykofman/open_circuit_detector.git
git -C open_circuit_detector checkout f908cb3
python check_detector.py open_circuit_detector
```

## What the model computes

The mesh uses a conservative flux balance. Each rectangular dielectric cell contributes half its transverse width to both parallel edges. Metal nodes are fixed, unlabelled exterior faces are insulating. The free-node matrix is factored once for all unit terminal excitations. The same edge weights recover charges at the terminals. Ground is included in charge balance.

The Maxwell matrix gives charge per length in C/m for a voltage vector. Pair capacitances are the negative off-diagonal entries in F/m. For an illustrative 1 mm line, multiply by 0.001 m and ignore end effects. The model omits inductance, losses and 3D end geometry.

## Results

[Raw matrices and mesh study](study/results.json) · [Connected example](study/connected.sp) · [Missing return](study/open.sp)

Two 10 × 10 µm conductors sit in a 100 × 60 µm domain with relative permittivity 3.9, grounded top and bottom, insulated sides and 0.25 µm mesh spacing. The plots show potential and electric field lines at 1 V left and 0 V right. These are illustrative dimensions.

| Edge gap (µm) | Mutual capacitance (pF/m) |
|---:|---:|
|2|231.76|
|4|130.06|
|8|72.31|
|12|49.72|
|16|36.92|
|20|28.44|
|12 with a centered, grounded 4 × 10 µm guard|9.06|

The guard reduces mutual coupling by 81.8% in this example. It also raises capacitance to ground. For the unguarded 12 µm gap the last mesh refinement from 0.25 to 0.125 µm changes coupling by 0.14%. This is a convergence indicator, not an absolute error bound. Tests cover analytical plates, series and parallel dielectrics, reciprocity, charge balance, scaling and invalid inputs.

The two synthetic SPICE fragments use an explicit reference port. Both carry the same extracted capacitances. Removing only the 1 kΩ right return produces one DC-floating node instead of zero. The graph check tests topology, independently of the capacitor values.

## Runtime comparison

On one local run, median over five alternating extractions after one warm-up per implementation, the original took 712 ms and the new solver took 81 ms (8.8× ratio). Python 3.14.4, NumPy 2.3.5, SciPy 1.16.3, one OpenBLAS thread. Timings depend on the machine.

The benchmark uses three driven terminals on identical 121 × 121 node masks. It includes assembly, factorization and extracting the terminal matrix, excluding plotting. It divides the old output by its assumed depth before comparison. The peak absolute matrix difference divided by the largest original entry was 0.21%. The side boundary discretizations differ. This comparison is separate from the original sponsor evaluation.
