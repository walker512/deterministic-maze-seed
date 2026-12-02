from hashlib import sha256
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from maze import generate, fingerprint, shortest_moves

HERE=Path(__file__).resolve().parent
FIX=json.loads((HERE/"example.json").read_text())


def flood(grid, start):
    reached={start}
    while True:
        expanded=set(reached)
        for i,line in enumerate(grid):
            for j,value in enumerate(line):
                if value=="." and any((i+dr,j+dc) in reached for dr,dc in ((1,0),(-1,0),(0,1),(0,-1))):
                    expanded.add((i,j))
        if expanded==reached:
            return reached
        reached=expanded


class MazeTests(unittest.TestCase):
    def test_fixed_fixture_and_stable_fingerprint(self):
        model=generate("start-fresh",7,9)
        self.assertEqual(model,FIX["puzzle"])
        self.assertEqual(fingerprint(model),"2bdaa1385e4c0e1e0173df2928d13a644e5335b019990fe3aa6e8e8740f8e9d1")
        self.assertEqual(shortest_moves(model),FIX["solution"])

    def test_independent_fixed_point_oracle_and_tree_for_60_seeds(self):
        rng=random.Random(12)
        for i in range(60):
            h,w=rng.choice((5,7,9,11)),rng.choice((5,7,9,11,13))
            puzzle=generate(f"sample-{i}",h,w)
            grid=puzzle["grid"]
            points={(y,x) for y,row in enumerate(grid) for x,ch in enumerate(row) if ch=="."}
            connected=flood(grid,tuple(puzzle["start"]))
            self.assertEqual(points,connected)
            edges=sum((r+1,c) in points for r,c in points)+sum((r,c+1) in points for r,c in points)
            self.assertEqual(edges,len(points)-1)
            self.assertIn(tuple(puzzle["goal"]),connected)

    def test_solution_reaches_goal_without_leaving_open_cells(self):
        for j in range(20):
            m=generate(f"seq-{j}",15,21)
            r,c=m["start"]
            for move in shortest_moves(m):
                dr,dc={"D":(1,0),"U":(-1,0),"R":(0,1),"L":(0,-1)}[move]
                r,c=r+dr,c+dc
                self.assertEqual(m["grid"][r][c],".")
            self.assertEqual([r,c],m["goal"])

    def test_largest_grid_is_bounded_and_solved(self):
        m=generate("big",61,61)
        self.assertEqual((len(m["grid"]),len(m["grid"][0])),(61,61))
        self.assertLess(len(shortest_moves(m)),61**2)
        self.assertTrue(all(row[0]==row[-1]=="#" for row in m["grid"]))

    def test_one_draw_is_reproducible_without_global_rng(self):
        result=generate("ascii_1",11,13)
        random.seed(13)
        self.assertEqual(generate("ascii_1",11,13),result)
        self.assertNotEqual(generate("ascii_2",11,13),result)

    def test_reject_invalid_dimensions_and_seed(self):
        for params in (("",5,5),("a/b",5,5),("é",5,5),("a",6,5),("a",3,5),("a",5,63),("a",True,5),("a",5,5.0)):
            with self.subTest(params=params),self.assertRaises(ValueError):
                generate(*params)

    def test_hash_matches_export_contract_exactly(self):
        payload=json.dumps(FIX["puzzle"],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
        self.assertEqual(fingerprint(FIX["puzzle"]),sha256(b"puzzle-grid/v1\x00"+payload).hexdigest())

    def test_actual_cli_omits_solution_unless_requested(self):
        cmd=[sys.executable,str(HERE/"maze.py"),"start-fresh","--rows","7","--cols","9"]
        with_moves=subprocess.run(cmd+["--include-solution"],capture_output=True,check=True)
        self.assertEqual(json.loads(with_moves.stdout),FIX)
        without=subprocess.run(cmd,capture_output=True,check=True)
        self.assertNotIn("solution",json.loads(without.stdout))
        bad=subprocess.run([sys.executable,str(HERE/"maze.py"),"start-fresh","--rows","6"],capture_output=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""))
