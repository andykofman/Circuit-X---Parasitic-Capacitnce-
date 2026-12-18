"""Run with the solver's codex/solver-validation checkout as the first argument."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, sys.argv[1])
from field_study import strips

root=Path(__file__).resolve().parents[1]
output=root/'public/fields/grid'
output.mkdir(parents=True,exist_ok=True)
ref=json.loads((root/'src/lib/fields.json').read_text())['runs']
rows=[]
for guard in (False,True):
    for gap in range(6 if guard else 2,21):
        x,y,labels,s = strips(gap,4,guard)
        c=s.capacitance*1e12
        assert np.max(abs(c-c.T)) < 1e-7 and np.max(abs(c.sum(axis=0)))<1e-7
        key=f'{gap}'+('-g' if guard else '')
        for r in ref:
            if r['gap']==gap and r['guard']==guard:
                np.testing.assert_allclose(r['matrix'],c,atol=1e-6)
        v=s.potential([1,0,0])
        assert v.min()>-1e-9 and v.max()<1+1e-9
        np.rint(v[::2,::2]*65535).astype('<u2').tofile(output/(key+'.bin'))
        rows.append(dict(key=key,gap=gap,guard=guard,mutual=round(-c[0,1],5),ground=round(-c[0,2],5)))
        print(key,rows[-1]['mutual'],flush=True)
(root/'src/lib/sweep.json').write_text(json.dumps(rows,indent=2)+'\n')

# For a floating strip, the extra terminal has zero net charge, not zero voltage.
from electrostatics import extract

floating = []
for gap in range(6, 21):
    x, y, labels, grounded = strips(gap, 4, True)
    labels[np.ix_(abs(y) <= 5, abs(x) <= 2)] = 4
    isolated = extract(x * 1e-6, y * 1e-6, labels, 3.9)
    matrix = isolated.capacitance * 1e12
    # Merging the strip with the grounded boundaries must reproduce the original solve.
    merge = np.vstack((np.eye(3), [0., 0., 1.]))
    np.testing.assert_allclose(merge.T @ matrix @ merge, grounded.capacitance * 1e12, atol=1e-7)
    strip_v = -matrix[3, 0] / matrix[3, 3]
    q = matrix @ [1., 0., 0., strip_v]
    assert abs(q[3]) < 1e-8 and abs(q.sum()) < 1e-7
    v = isolated.potential([1., 0., 0., strip_v])
    assert 0 < strip_v < 1 and v.min() > -1e-9 and v.max() < 1+1e-9
    key = f'{gap}-f'
    np.rint(v[::2, ::2] * 65535).astype('<u2').tofile(output / (key + '.bin'))
    floating.append(dict(key=key, gap=gap, guard=True, mutual=round(-q[1], 5),
                         ground=round(-q[2], 5), strip=round(strip_v, 6)))
    print(key, floating[-1], flush=True)
(root / 'src/lib/floating.json').write_text(json.dumps(floating, indent=2) + '\n')
