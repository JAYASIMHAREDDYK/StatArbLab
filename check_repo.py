"""Enforce the small-file and market-data exclusions on Git's index."""
import subprocess
from pathlib import Path
import nbformat

metadata = {
    'data/events/SOURCES.md', 'data/events/terms.csv', 'data/events/sectors.csv',
    'data/pit/sector_updates.csv', 'data/pit/sectors.json', 'data/history/spinoffs.csv',
}
tracked = subprocess.check_output(['git','ls-files','-z']).decode().split('\0')
for name in filter(None,tracked):
    path = Path(name)
    forbidden = (name.startswith('data/') or path.suffix.lower() in {
        '.parquet','.csv','.zip','.gz','.arrow','.xlsx','.sqlite','.duckdb','.html',
        '.pem','.key','.h5','.feather','.pyc'})
    if ((forbidden and name not in metadata) or path.stat().st_size>1_000_000 or
            any(x.startswith(('.venv','.env')) or x in {'venv','results','__pycache__'}
                or x.endswith('_results') for x in path.parts)):
        raise SystemExit(f'Unexpected tracked file: {name}')
    if path.suffix=='.ipynb':
        notebook = nbformat.read(path,as_version=4)
        nbformat.validate(notebook)
        if any(cell.get('outputs') or cell.get('attachments') for cell in notebook.cells):
            raise SystemExit(f'Clear embedded data in {name}')
print('Tracked file and notebook checks passed')
