"""./plexi layout examples/enemy.plexi [output folder]     write C and print the memory layout"""
import sys
from pathlib import Path

from compiler import CompileError, emit, read_files, report, understand


def main():
    path = Path(sys.argv[1])
    folder = Path(sys.argv[2] if len(sys.argv) > 2 else "build")
    try:
        module = understand(read_files(path))
    except CompileError as error:
        print(f"{path}, {error}")
        return 1
    header, source = emit(module, path.stem)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{path.stem}.h").write_text(header)
    (folder / f"{path.stem}.c").write_text(source)
    print(report(module))
    return 0


if __name__ == "__main__":
    sys.exit(main())
