# counts Python files under data/raw
# does not split or train anything yet

from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"


def find_python_files(raw_dir):
    if not raw_dir.exists():
        return []
    return sorted(path for path in raw_dir.rglob("*.py") if path.is_file())


def project_names(py_files, raw_dir):
    names = set()
    for path in py_files:
        relative = path.relative_to(raw_dir)
        # first folder under raw/ is the project
        if len(relative.parts) > 1:
            names.add(relative.parts[0])
        else:
            names.add("(files sitting directly in raw/)")
    return sorted(names)


def main():
    files = find_python_files(RAW_DIR)
    print("raw folder:", RAW_DIR)
    print("python files found:", len(files))

    names = project_names(files, RAW_DIR)
    if not names:
        print("no project folders yet")
    else:
        print("projects:")
        for name in names:
            print(" ", name)

    # TODO: 70/30 train/test split
    # TODO: tokenize files for the letter and word n-grams
    # TODO: keep training and testing files separate so they do not get mixed
    # TODO: save the prepared files under data/processed/


if __name__ == "__main__":
    main()
