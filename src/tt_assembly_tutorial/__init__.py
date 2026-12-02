from pathlib import Path
def main() -> None:
    print("Hello from tt-assembly-tutorial!")

def project_root(arg: str | Path | None = None):
    current_file_path = Path(__file__).resolve()
    root = current_file_path.parent.parent.parent
    if arg is not None:
        if isinstance(arg, str) and arg.startswith('/'):
            arg = arg[1:]
        return root / arg
    return root
