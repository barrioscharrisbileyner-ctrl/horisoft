#!/usr/bin/env python3
"""Crea un ZIP del proyecto omitiendo secretos, bases y archivos generados."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


EXCLUDED_DIRECTORIES = {
    '.git',
    '.venv',
    'venv',
    'node_modules',
    '.gradle',
    'build',
    'staticfiles',
    'private_media',
    '__pycache__',
}
EXCLUDED_NAMES = {
    '.env',
    'db.sqlite3',
    'test_db.sqlite3',
    '.coverage',
    'local.properties',
}
EXCLUDED_SUFFIXES = {
    '.sqlite3',
    '.db',
    '.dump',
    '.bak',
    '.pyc',
    '.apk',
    '.aab',
    '.log',
}


def should_exclude(relative_path: Path) -> bool:
    if any(part in EXCLUDED_DIRECTORIES for part in relative_path.parts):
        return True
    name = relative_path.name
    if name in EXCLUDED_NAMES or name.startswith('.coverage.'):
        return True
    if name.startswith('.env.') and name != '.env.example':
        return True
    return relative_path.suffix.lower() in EXCLUDED_SUFFIXES


def create_archive(project_root: Path, output: Path) -> int:
    project_root = project_root.resolve()
    output = output.resolve()
    if project_root == output or project_root in output.parents:
        raise ValueError('El ZIP debe guardarse fuera de la carpeta del proyecto.')

    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    included = 0
    with ZipFile(output, 'w', compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in project_root.rglob('*'):
            if not path.is_file() or path.is_symlink():
                continue
            relative_path = path.relative_to(project_root)
            if should_exclude(relative_path):
                continue
            archive.write(path, relative_path.as_posix())
            included += 1
    return included


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'output',
        nargs='?',
        type=Path,
        help='Ruta del ZIP de salida (por defecto, ../horisoft-kit-entrega.zip).',
    )
    arguments = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    output = arguments.output or project_root.parent / 'horisoft-kit-entrega.zip'

    try:
        included = create_archive(project_root, output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f'ZIP creado: {output.resolve()} ({included} archivos)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
