"""Print what changed since the last release tag: commits, files and locked dependency versions."""

import json
import subprocess
import tomllib


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).rstrip()


def npm_packages(ref: str) -> dict[str, dict]:
    return json.loads(git("show", f"{ref}:frontend/package-lock.json"))["packages"]


def python_packages(ref: str) -> dict[str, str]:
    return {p["name"]: p["version"] for p in tomllib.loads(git("show", f"{ref}:poetry.lock"))["package"]}


def print_npm_changes(tag: str) -> None:
    old, new = npm_packages(tag), npm_packages("HEAD")
    direct = {*new[""].get("dependencies", {}), *new[""].get("devDependencies", {})}
    for path in sorted(old.keys() | new.keys()):
        before, after = old.get(path, {}).get("version"), new.get(path, {}).get("version")
        if not path or before == after:
            continue
        name = path.removeprefix("node_modules/")
        kind = "direct" if name in direct else "indirect"
        dev = ", dev" if new.get(path, old.get(path, {})).get("dev") else ""
        print(f"  {name} {before} -> {after} ({kind}{dev})")


def print_python_changes(tag: str) -> None:
    old, new = python_packages(tag), python_packages("HEAD")
    for name in sorted(old.keys() | new.keys()):
        if old.get(name) != new.get(name):
            print(f"  {name} {old.get(name)} -> {new.get(name)}")


def main() -> None:
    tag = git("describe", "--tags", "--abbrev=0", "--match", "v*")
    print(f"Last release: {tag}\n\nCommits:")
    print(git("log", "--format=  %h %an: %s", f"{tag}..HEAD") or "  none")
    print("\nFiles:")
    print(git("diff", "--stat", f"{tag}..HEAD") or "  none")
    print("\nnpm (frontend/package-lock.json):")
    print_npm_changes(tag)
    print("\nPython (poetry.lock; see pyproject.toml for which are direct):")
    print_python_changes(tag)


if __name__ == "__main__":
    main()
