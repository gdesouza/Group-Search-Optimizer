#!/usr/bin/env python3
"""Run native tests and validate all ports against the original MATLAB oracle."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import unittest
from run import ROOT, build, commands, execute, sample


class ConformanceTests(unittest.TestCase):
    def test_matlab_fixtures(self):
        fixtures = json.loads((Path(__file__).parent/"reference/fixtures.json").read_text())
        self.assertGreaterEqual(len(fixtures), 19)
        for fixture in fixtures:
            for language in commands():
                with self.subTest(language=language, fixture=fixture):
                    r = sample(language, fixture["objective"], fixture["dimensions"],
                               fixture["iterations"], fixture["population"], fixture["seed"],
                               1, 0, fixture["producers"])[0]
                    self.assertEqual(r["evaluations"], fixture["evaluations"])
                    self.assertTrue(math.isclose(r["best_fitness"], fixture["best_fitness"], rel_tol=1e-9, abs_tol=1e-9), (r, fixture))
                    for actual, expected in zip(r["best_position"], fixture["best_position"]):
                        self.assertTrue(math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9), (r, fixture))

    def test_cli_rejections(self):
        for language, command in commands().items():
            for args in (("unknown",3,1,12,42,1,0,1), ("sphere",1,1,12,42,1,0,1),
                         ("sphere",3,-1,12,42,1,0,1), ("sphere",3,1,12,42,0,0,1),
                         ("sphere",3,1,12,-1,1,0,1), ("sphere",3,1,12,42,1,0,13)):
                with self.subTest(language=language,args=args):
                    run = subprocess.run(command+list(map(str,args)),text=True,capture_output=True)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertEqual(run.stdout, "")

    def test_repeated_runs(self):
        for language in commands():
            rows = sample(language,"sphere",3,20,12,0xFFFFFFFF,2,1,1)
            self.assertEqual([r["seed"] for r in rows],[0xFFFFFFFF,0])


if __name__ == "__main__":
    try:
        build()
        env = os.environ.copy()
        env.setdefault("GOCACHE", str(ROOT/".build/go-cache"))
        env.setdefault("CARGO_HOME", str(ROOT/".build/cargo-home"))
        for command,cwd in (([sys.executable,"-m","unittest","discover","-s","python","-v"],ROOT),
                            (["go","test","./..."], ROOT/"go"),
                            (["cargo","test","--locked","--offline"], ROOT/"rust")):
            subprocess.run(command,cwd=cwd,env=env,check=True)
    except subprocess.CalledProcessError as error:
        print(error.stdout+error.stderr,file=sys.stderr)
        sys.exit(error.returncode)
    unittest.main(verbosity=2)
