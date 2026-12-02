"""Generate and check a seeded, uniquely solvable offline maze."""
from __future__ import annotations
import argparse
from collections import deque
from hashlib import sha256
import json
import re
import sys

SEED = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
DIRECTIONS = (("U",-1,0),("D",1,0),("L",0,-1),("R",0,1))


class Draw:
    """Specified portable deterministic sampler. Not for security tokens."""
    def __init__(self, seed):
        self.seed=seed.encode("ascii")
        self.counter=0

    def pick(self, n):
        limit=2**64 - (2**64 % n)
        while True:
            data=b"maze-dfs/v1\0"+self.seed+b"\0"+self.counter.to_bytes(8,"big")
            self.counter+=1
            x=int.from_bytes(sha256(data).digest()[:8],"big")
            if x<limit:
                return x%n


def dimensions(value, label):
    if type(value) is not int or not 5<=value<=61 or value%2!=1:
        raise ValueError(f"{label}: expected an odd integer from 5 to 61")
    return value


def fingerprint(puzzle):
    canonical=json.dumps(puzzle,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
    return sha256(b"puzzle-grid/v1\0"+canonical).hexdigest()


def generate(seed, rows, cols):
    """Return the puzzle grid with fixed start and goal as canonical JSON-ready data."""
    if type(seed) is not str or not SEED.fullmatch(seed):
        raise ValueError("seed: expected 1..80 ASCII letters/digits with optional dot, underscore or hyphen")
    rows=dimensions(rows,"rows")
    cols=dimensions(cols,"columns")
    draw=Draw(seed)
    grid=[["#"]*cols for _ in range(rows)]
    grid[1][1]="."
    stack=[(1,1)]
    while stack:
        row,col=stack[-1]
        candidates=[]
        for _,dr,dc in DIRECTIONS:
            nr,nc=row+2*dr,col+2*dc
            if 1<=nr<rows-1 and 1<=nc<cols-1 and grid[nr][nc]=="#":
                candidates.append((nr,nc,dr,dc))
        if not candidates:
            stack.pop()
            continue
        nr,nc,dr,dc=candidates[draw.pick(len(candidates))]
        grid[row+dr][col+dc]=grid[nr][nc]="."
        stack.append((nr,nc))
    return {"grid":["".join(row) for row in grid],"start":[1,1],"goal":[rows-2,cols-2]}


def shortest_moves(puzzle):
    """Reference BFS for a generated puzzle; reject a disconnected goal."""
    grid=puzzle["grid"]
    start,goal=map(tuple,(puzzle["start"],puzzle["goal"]))
    queue=deque([start])
    parent={start:None}
    while queue:
        current=queue.popleft()
        if current==goal:
            moves=[]
            while parent[current] is not None:
                current,move=parent[current]
                moves.append(move)
            return "".join(reversed(moves))
        row,col=current
        for move,dr,dc in DIRECTIONS:
            nr,nc=row+dr,col+dc
            candidate=(nr,nc)
            if 0<=nr<len(grid) and 0<=nc<len(grid[nr]) and grid[nr][nc]=="." and candidate not in parent:
                parent[candidate]=(current,move)
                queue.append(candidate)
    raise ValueError("puzzle is disconnected")


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed")
    parser.add_argument("--rows",type=int,default=11)
    parser.add_argument("--cols",type=int,default=11)
    parser.add_argument("--include-solution",action="store_true",help="emit moves for a reproducible test fixture")
    args=parser.parse_args(argv)
    try:
        puzzle=generate(args.seed,args.rows,args.cols)
    except ValueError as error:
        print(f"deterministic-maze-seed: {error}",file=sys.stderr)
        return 2
    solution=shortest_moves(puzzle)
    report={"algorithm":"maze-dfs/v1","puzzle":puzzle,"puzzle_sha256":fingerprint(puzzle),"shortest_move_count":len(solution)}
    if args.include_solution:
        report["solution"]=solution
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
