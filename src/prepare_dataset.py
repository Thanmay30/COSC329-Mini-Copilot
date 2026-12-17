"""Copy the restored projects into a training set and a test set.

Each project stays entirely on one side. With the ten pinned projects, the split keeps the combination of seven projects whose Python-file count is closest to 70 percent. A tie goes to the combination that comes first by folder name. The copied trees are data/processed/train and data/processed/test.
"""

import itertools
import shutil
import sys
from pathlib import Path

TRAIN_FRACTION = 0.70
TRAIN_PROJECTS = 7
MIN_PROJECTS = 10

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
TRAIN_DIR = PROCESSED_DIR / "train"
TEST_DIR = PROCESSED_DIR / "test"
SPLIT_INFO = PROCESSED_DIR / "split-info.txt"


def stop(message):
    print(message)
    sys.exit(1)


def project_folders(raw_dir):
    if not raw_dir.exists():
        return []
    return sorted(path for path in raw_dir.iterdir() if path.is_dir())


def python_files(project_dir):
    return sorted(path for path in project_dir.rglob("*.py") if path.is_file())


def choose_split(counted):
    """
    keep 7 whole projects for training.
    try every combination and keep the one whose .py count is closest to 70%.
    a tie goes to the combination that comes first by folder name.
    """
    if len(counted) != MIN_PROJECTS:
        stop(
            "expected "
            + str(MIN_PROJECTS)
            + " projects so the search can pick 7 for training. found "
            + str(len(counted))
        )
    total_files = sum(count for _, count in counted)
    target = total_files * TRAIN_FRACTION
    ordered = sorted(counted, key=lambda item: item[0].name)
    best = None
    for combo in itertools.combinations(ordered, TRAIN_PROJECTS):
        train_files = sum(count for _, count in combo)
        diff = abs(train_files - target)
        name_key = tuple(project.name for project, _ in combo)
        if best is None or (diff, name_key) < best[0]:
            best = ((diff, name_key), combo, train_files)
    train = [project for project, _ in best[1]]
    train_names = {project.name for project in train}
    test = [project for project, _ in ordered if project.name not in train_names]
    return train, test, total_files, best[2]


def check_no_overlap(train_projects, test_projects):
    overlap = set(train_projects) & set(test_projects)
    if overlap:
        names = ", ".join(sorted(path.name for path in overlap))
        stop("these projects ended up in both train and test: " + names)


def clear_output_dir(folder):
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)


def copy_project(project_dir, dest_root):
    files = python_files(project_dir)
    copied = 0
    for src in files:
        relative = src.relative_to(RAW_DIR)
        dest = dest_root / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        copied += 1
    return copied


def projects_on_disk(folder):
    if not folder.exists():
        return []
    return sorted(path.name for path in folder.iterdir() if path.is_dir())


def percentage(part, total):
    if total == 0:
        return 0.0
    return 100.0 * part / total


def write_split_info(train_rows, test_rows):
    train_files = sum(count for _, count in train_rows)
    test_files = sum(count for _, count in test_rows)
    total_files = train_files + test_files
    lines = [
        "Total projects: " + str(len(train_rows) + len(test_rows)),
        "Total Python files: " + str(total_files),
        "",
        "Training projects:",
    ]
    for name, count in train_rows:
        lines.append("- " + name + ": " + str(count) + " Python files")
    lines.append("Training Python files: " + str(train_files))
    lines.append("Training percentage: " + format(percentage(train_files, total_files), ".2f") + "%")
    lines.append("")
    lines.append("Testing projects:")
    for name, count in test_rows:
        lines.append("- " + name + ": " + str(count) + " Python files")
    lines.append("Testing Python files: " + str(test_files))
    lines.append("Testing percentage: " + format(percentage(test_files, total_files), ".2f") + "%")
    lines.append("")
    lines.append("Splitting method:")
    lines.append(
        '"Project-level split chosen to minimize the difference from a 70/30 file-count split while keeping projects completely separate."'
    )
    lines.append("")
    SPLIT_INFO.write_text("\n".join(lines))


def print_summary(train_rows, test_rows):
    train_files = sum(count for _, count in train_rows)
    test_files = sum(count for _, count in test_rows)
    total_files = train_files + test_files
    print("Total projects:", len(train_rows) + len(test_rows))
    print("Total Python files:", total_files)
    print()
    print("Training projects:", len(train_rows))
    print("Training Python files:", train_files)
    print("Training percentage:", format(percentage(train_files, total_files), ".2f") + "%")
    print()
    print("Testing projects:", len(test_rows))
    print("Testing Python files:", test_files)
    print("Testing percentage:", format(percentage(test_files, total_files), ".2f") + "%")
    print()
    print("Training projects:")
    for name, count in train_rows:
        print("- " + name + " (" + str(count) + " .py files)")
    print()
    print("Testing projects:")
    for name, count in test_rows:
        print("- " + name + " (" + str(count) + " .py files)")
    print()
    print("wrote", SPLIT_INFO)


def main():
    projects = project_folders(RAW_DIR)
    print("raw folder:", RAW_DIR)
    print("project folders found:", len(projects))

    if len(projects) < MIN_PROJECTS:
        stop(
            "need at least "
            + str(MIN_PROJECTS)
            + " project folders in data/raw/. found "
            + str(len(projects))
            + ".\nput one real open-source Python project in each folder, then run this again."
        )

    counted = []
    empty = []
    for project in projects:
        count = len(python_files(project))
        if count == 0:
            empty.append(project)
        counted.append((project, count))
    if empty:
        print("these project folders have no .py files:")
        for project in empty:
            print("- " + project.name)
        stop("download the real project code into those folders before splitting")

    train_projects, test_projects, total_files, train_files = choose_split(counted)
    check_no_overlap(train_projects, test_projects)
    train_pct = percentage(train_files, total_files)
    if abs(train_pct - 70) > 5:
        stop(
            "best project-level split is "
            + format(train_pct, ".2f")
            + "% training, which is not close to 70%. stopped before rewriting the split."
        )

    clear_output_dir(TRAIN_DIR)
    clear_output_dir(TEST_DIR)

    train_rows = []
    for project in sorted(train_projects, key=lambda path: path.name):
        train_rows.append((project.name, copy_project(project, TRAIN_DIR)))

    test_rows = []
    for project in sorted(test_projects, key=lambda path: path.name):
        test_rows.append((project.name, copy_project(project, TEST_DIR)))

    train_names = projects_on_disk(TRAIN_DIR)
    test_names = projects_on_disk(TEST_DIR)
    overlap = set(train_names) & set(test_names)
    if overlap:
        stop("train and test both contain: " + ", ".join(sorted(overlap)))

    write_split_info(train_rows, test_rows)
    print()
    print_summary(train_rows, test_rows)


if __name__ == "__main__":
    main()
