import chess, random, csv, subprocess, statistics, platform
from pathlib import Path
out = Path('_build/pilot')
out.mkdir(parents=True, exist_ok=True)
rows = []
for game in range(24):
    rng = random.Random(700+game)
    board = chess.Board()
    for ply in range(1,41):
        moves = sorted(m.uci() for m in board.legal_moves)
        if not moves: break
        board.push_uci(rng.choice(moves))
        if ply%4: continue
        fen = board.fen()
        def count(depth):
            return int(subprocess.check_output(['_build/default/engine/cli.exe','perft',str(depth),fen]))
        x = count(1)
        assert x == board.legal_moves.count()
        rows.append((game,ply,fen,x,count(3)))
train = [r for r in rows if r[0]<16]
test = [r for r in rows if r[0]>=16]
mean = statistics.mean
mx,my = [mean(r[i] for r in train) for i in (3,4)]
slope = sum((x-mx)*(y-my) for *_,x,y in train)/sum((x-mx)**2 for *_,x,y in train)
models = [lambda x: my,lambda x: x**3,lambda x: max(0,my+slope*(x-mx))]
with (out/'data.csv').open('w') as f:
    w = csv.writer(f)
    w.writerow('game ply fen legal leaves mean cubic linear'.split())
    for r in rows: w.writerow([*r,*(m(r[3]) for m in models)])
report = f"""# Workload pilot

MEASURED {subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()} with OCaml {subprocess.check_output(['ocamlc','-version'], text=True).strip()}, dune {subprocess.check_output(['dune','--version'], text=True).strip()}, Python {platform.python_version()}, chess {chess.__version__}.
{platform.platform()} {platform.processor().strip() or platform.machine()}
Random legal games 0–15 train ({len(train)} positions), 16–23 test ({len(test)} positions).
Predict depth-three leaf counts using legal move count x. No search decisions or Elo tests.
From Algorab root with Python chess installed, run `dune build engine/cli.exe && python3 pilot/workload.py`.
Linear fit uses max(0, {my} + {slope} * (x - {mx})).
Test mean absolute error in leaves, lower is better.

"""
for name,m in zip(['Training mean','x cubed','Linear'],models):
    report += f'- {name} {mean(abs(m(x)-y) for *_,x,y in test):.2f}\n'
print(report)
(out/'results.md').write_text(report)
