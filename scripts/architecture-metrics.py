"""Inspect committed Naxus trees offline, without checking out other sessions."""
import argparse
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess

SCOPES = {
    "common": ("naxus", ["compiler/src/project"]),
    "language": ("naxus", ["compiler/src/semantic/types"]),
    "compiler": ("naxus", ["compiler/src"]),
    "runtime": ("naxus", ["compiler/runtime"]),
    "concurrency": ("naxus", ["compiler/src/semantic/body/concurrency"]),
    "packages": ("naxus", ["compiler/packages/@naxus"]),
    "web": ("naxus", ["compiler/src/" + name for name in
                      ("template", "routing", "store", "codegen/html", "codegen/js")]),
    "desktop": ("naxus-benchmarks", ["benchmarks/desktop-" + name for name in
                                     ("events", "city", "graphics", "text")]),
    "dbms": ("naxus-dbms", ["src/sql"]),
    "tooling": ("naxus", ["cli/src", "tools/pm/src", "tools/lsp/src", "tools/dev/src", "tools/debug/src"]),
    "ide": ("naxus-docs", ["design/m30-operations.md", "design/m30-focus-air.md"]),
}
EXTENSIONS = {".nx", ".rs", ".h", ".c", ".S", ".js", ".mjs", ".m", ".inc", ".py"}
IMPORT = re.compile(r"""^\s*import\s+[^;\n]*?\bfrom\s*['"](\.[^'"]+)['"]""", re.M)


def git(repo, *args, data=None):
    return subprocess.check_output(["git", "-C", str(repo), *args], input=data)


def snapshot(repo, revision, roots):
    sha = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    entries = {}
    for row in git(repo, "ls-tree", "-rz", sha, "--", *roots).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, kind, oid = meta.split()
        path = name.decode()
        if kind == b"blob" and mode.startswith(b"100") and (
                PurePosixPath(path).suffix in EXTENSIONS or path in roots):
            entries[path] = oid
    contents = git(repo, "cat-file", "--batch", data=b"".join(oid + b"\n" for oid in entries.values()))
    offset = 0
    files = {}
    for path, oid in entries.items():
        end = contents.index(b"\n", offset)
        key, kind, length = contents[offset:end].split()
        if key != oid or kind != b"blob":
            raise ValueError(path)
        offset = end + int(length) + 2
        files[path] = contents[end+1:offset-1]
    return sha, files


def dependencies(files):
    # Only internal relative named imports in self-hosted compiler code.
    edges = {}
    unresolved = []
    for path, data in files.items():
        edges[path] = set()
        for spec in IMPORT.findall(data.decode()):
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
            if dest in files:
                edges[path].add(dest)
            else:
                unresolved.append([path, spec])

    def reachable(path):
        seen = set()
        todo = [path]
        while todo:
            for other in edges[todo.pop()] - seen:
                seen.add(other)
                todo.append(other)
        return seen

    probes = {}
    for suffix in ("semantic/checker.nx", "driver/front-end.nx", "codegen/js/js-build.nx",
                   "codegen/js/js-emitter.nx"):
        path = "compiler/src/" + suffix
        if path in files:
            result = reachable(path)
            probes[suffix] = {"dependencies": len(result),
                              "llvm": sum("/codegen/llvm/" in p for p in result)}
    return {"edges": sum(map(len, edges.values())), "unresolved": unresolved,
            "cycle_members": sorted(p for p in files if p in reachable(p)), "probes": probes}


def report(root, revisions):
    result = {"commits": {}, "domains": {}}
    for repo in sorted({name for name, _ in SCOPES.values()}):
        scopes = {k: v for k, (r, v) in SCOPES.items() if r == repo}
        roots = sorted({item for scope in scopes.values() for item in scope})
        sha, data = snapshot(root / repo, revisions.get(repo, "HEAD"), roots)
        result["commits"][repo] = sha
        for domain, names in scopes.items():
            def inside(path):
                return any(path == n or path.startswith(n + "/") for n in names)
            subset = {p: b for p, b in data.items() if inside(p)}
            missing = [n for n in names if not any(p == n or p.startswith(n + "/") for p in subset)]
            if domain == "ide":
                result["domains"][domain] = {"design_files": len(subset), "missing": missing}
                continue
            files = {p: b for p, b in subset.items()
                     if not (p.endswith(".test.nx") or PurePosixPath(p).name.startswith("test_"))}
            lengths = {p: len(b.splitlines()) for p, b in files.items()}
            result["domains"][domain] = {
                "files": len(files), "lines": sum(lengths.values()), "missing": missing,
                "excluded_tests": len(subset)-len(files),
                "largest": sorted(lengths.items(), key=lambda row: (-row[1], row[0]))[:3]}
            if domain == "compiler":
                result["imports"] = dependencies({p: b for p, b in files.items() if p.endswith(".nx")})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--ref", action="append", default=[], metavar="REPO=REV")
    args = parser.parse_args()
    revisions = {}
    for arg in args.ref:
        name, _, rev = arg.partition("=")
        if name not in {r for r, _ in SCOPES.values()} or not rev or name in revisions:
            parser.error("invalid or repeated --ref: " + arg)
        revisions[name] = rev
    result = report(args.root, revisions)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if any(v["missing"] for v in result["domains"].values()) or result["imports"]["unresolved"]:
        raise SystemExit("Incomplete scope. Check missing paths, imports and selected commits.")


if __name__ == "__main__":
    main()
