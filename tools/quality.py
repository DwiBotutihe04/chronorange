"""Dependency-free quality gate: compile, AST lint, secrets, coverage."""
import ast
import compileall
import pathlib
import re
import sys
import trace
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRET = re.compile(r"(ghp_|github_pat_|sk-[A-Za-z0-9]|BEGIN .*PRIVATE KEY)")


def lint():
    problems = []
    for path in sorted(ROOT.rglob("*.py")):
        if ".git" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bad = alias.name in {"os", "subprocess", "socket"}
                    if bad and path.parent.name == "chronorange":
                        rel = path.relative_to(ROOT)
                        problems.append(f"{rel}: runtime import {alias.name}")
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in {"eval", "exec"}:
                problems.append(f"{path.relative_to(ROOT)}:{node.lineno}: eval/exec")
        if path.name != "quality.py" and SECRET.search(text):
            problems.append(f"{path.relative_to(ROOT)}: possible secret")
        for number, line in enumerate(text.splitlines(), 1):
            if len(line) > 100:
                problems.append(f"{path.relative_to(ROOT)}:{number}: line >100 chars")
    return problems


def coverage_percent():
    tracer = trace.Trace(count=1, trace=0, ignoredirs=[sys.prefix])
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    result = tracer.runfunc(unittest.TextTestRunner(verbosity=0).run, suite)
    if not result.wasSuccessful():
        return 0.0
    counts = tracer.results().counts
    core = ROOT / "chronorange" / "core.py"
    code = compile(core.read_text(), str(core), "exec")
    executable = set()
    stack = [code]
    while stack:
        current = stack.pop()
        executable.update(line for _, _, line in current.co_lines()
                              if line and line > 52)
        stack.extend(c for c in current.co_consts if hasattr(c, "co_lines"))
    covered = {line for (filename, line), hits in counts.items()
               if pathlib.Path(filename) == core and hits}
    return 100.0 * len(executable & covered) / max(1, len(executable))


def main():
    ok = compileall.compile_dir(ROOT / "chronorange", quiet=1)
    problems = lint()
    coverage = coverage_percent()
    print(f"compileall={'ok' if ok else 'FAIL'}")
    print(f"ast_lint={'ok' if not problems else 'FAIL'}")
    for problem in problems:
        print(" ", problem)
    print(f"core_line_coverage={coverage:.1f}% (stdlib trace, tests included)")
    raise SystemExit(0 if ok and not problems and coverage >= 85 else 1)


if __name__ == "__main__":
    main()
