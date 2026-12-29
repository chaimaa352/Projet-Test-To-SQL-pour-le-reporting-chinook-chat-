"""Téléchargement reproductible de Chinook 1.4.5, sans transformation."""
from pathlib import Path
import hashlib
import urllib.request

URL = 'https://github.com/lerocha/chinook-database/releases/download/v1.4.5/Chinook_Sqlite.sqlite'
SHA256 = 'bdf635be69850bd3be09c9a2dbeef7ddfb80036bd3ef3381383cd03b61e4a61a'
TARGET = Path(__file__).resolve().parents[1] / 'data' / 'database.sqlite'

def prepare_database():
    content = TARGET.read_bytes() if TARGET.exists() else urllib.request.urlopen(URL, timeout=60).read()
    if hashlib.sha256(content).hexdigest() != SHA256:
        raise ValueError('Empreinte différente : base conservée intacte, vérifier la source.')
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    if not TARGET.exists():
        TARGET.write_bytes(content)
    print('Base Chinook vérifiée :', TARGET)

if __name__ == '__main__':
    prepare_database()
