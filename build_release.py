"""Bundle the standalone app, public documentation, examples and tests."""
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from coverage_export import EXAMPLES, ROOT, export

# Never sweep a working directory into a release. Users may keep private backups there.
PUBLIC_FILES = (
    'index.html', 'LICENSE', 'README.md', 'COVERAGE.md', 'LAB-VALIDATION.md',
    'conversion-coverage.csv', 'test.py', 'csv_checks.py', 'extended_checks.py',
    'model_check.py', 'service_checks.py', 'migration_checks.py', 'coverage_export.py', 'build_release.py', '.gitignore',
    *(f'examples/{name}' for name in EXAMPLES.values()),
    'exports/COMPARISON.md', 'exports/Portshift-comparison.csv',
    'exports/Portshift-comparison.xlsx',
)


def build():
    folder = ROOT/'exports'
    export(folder)
    with tempfile.TemporaryDirectory() as tmp:
        check = Path(tmp)
        bundle = check/'Portshift.zip'
        with ZipFile(bundle,'w',compression=ZIP_DEFLATED) as archive:
            for name in PUBLIC_FILES:
                source = ROOT/name
                if source.resolve() != source:
                    raise ValueError(f'Refusing to package a symbolic link at {name}')
                archive.write(source, 'Portshift/'+name)
        with ZipFile(bundle) as archive:
            archive.extractall(check)
        subprocess.run([sys.executable,'-B','test.py'],cwd=check/'Portshift',check=True)
        (folder/bundle.name).write_bytes(bundle.read_bytes())
        print(f'Packaged and tested {len(PUBLIC_FILES)} files in exports/{bundle.name}')


if __name__=='__main__':
    build()
