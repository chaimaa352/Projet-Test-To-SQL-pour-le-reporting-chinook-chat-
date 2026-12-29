from src.schema import get_schema
from src.chain import generate_sql

if __name__ == '__main__':
    print(get_schema())
    for version in ('v1', 'v2'):
        print(version, generate_sql('Combien de factures sont enregistrées ?', version))
