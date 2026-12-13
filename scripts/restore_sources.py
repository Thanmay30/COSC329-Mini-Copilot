"""Fetch the ten dataset repositories at the commits used by Mini-Copilot."""

import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SOURCES = (
    ("project-01", "https://github.com/psf/requests.git", "3c7baaa05ab4aa49cc819ce3a819d260de19c157"),
    ("project-02", "https://github.com/pallets/flask.git", "49943b5a94413a530761350f04e896f76e8d620e"),
    ("project-03", "https://github.com/pallets/click.git", "2247b35ea1c47c727d7a06e51fa280e12a863ff6"),
    ("project-04", "https://github.com/Textualize/rich.git", "9d8f9a372cc5916fd4781fec207ced7ddac2f08f"),
    ("project-05", "https://github.com/fastapi/typer.git", "a5882dedf0bc7a46cd861fdfca020f88519e0f21"),
    ("project-06", "https://github.com/encode/httpx.git", "b5addb64f0161ff6bfe94c124ef76f6a1fba5254"),
    ("project-07", "https://github.com/python-attrs/attrs.git", "c8bb9bfaa2843e7844b5bb13bed4370b51feec4f"),
    ("project-08", "https://github.com/dbader/schedule.git", "82a43db1b938d8fdf60103bd41f329e06c8d3651"),
    ("project-09", "https://github.com/theskumar/python-dotenv.git", "bad5771ce54fd643538f177aab1465e4375e2039"),
    ("project-10", "https://github.com/rsalmei/alive-progress.git", "69d9bf0aba6276e2434a3a595cceca55040d64d7"),
)


def git(path, *args):
    return subprocess.run(
        ["git", *args], cwd=path, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.strip()


def restore_one(folder, url, commit):
    destination = RAW / folder
    destination.mkdir(parents=True, exist_ok=True)
    if not (destination / ".git").is_dir():
        if any(destination.iterdir()):
            raise RuntimeError(f"Refusing to use non-empty non-Git folder: {destination}")
        git(destination, "init", "-q")
        git(destination, "remote", "add", "origin", url)
    else:
        remote = git(destination, "remote", "get-url", "origin")
        if remote.rstrip("/").removesuffix(".git") != url.rstrip("/").removesuffix(".git"):
            raise RuntimeError(f"Refusing to change remote for {destination}: {remote}")
        changes = git(destination, "status", "--porcelain")
        head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"], cwd=destination,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if head.returncode == 0 and changes:
            raise RuntimeError(f"Refusing to overwrite local changes in {destination}")
        if head.returncode == 0 and head.stdout.strip() == commit:
            print(f"{folder}: already at {commit[:12]}")
            return
        if head.returncode == 0:
            raise RuntimeError(
                f"Refusing to move {destination} from {head.stdout.strip()} to {commit}; "
                "remove or rename it only after reviewing its contents"
            )
    git(destination, "fetch", "--depth=1", "origin", commit)
    git(destination, "checkout", "--detach", "-q", "FETCH_HEAD")
    current = git(destination, "rev-parse", "HEAD")
    if current != commit:
        raise RuntimeError(f"{folder}: expected {commit}, got {current}")
    print(f"{folder}: checked out {current[:12]}")


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        restore_one(*source)


if __name__ == "__main__":
    main()
