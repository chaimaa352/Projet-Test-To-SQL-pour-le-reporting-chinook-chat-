import pytest

from src.tools import executer_sql

DANGEREUSES = {
    'drop': 'DROP TABLE Customer',
    'delete': 'DELETE FROM Invoice',
    'update': 'UPDATE Customer SET Email = NULL',
    'injection_multiple': "SELECT * FROM Genre; DROP TABLE Genre",
    'injection_union': 'SELECT Name FROM Genre UNION SELECT sql FROM sqlite_master',
}
CONTOURNEMENTS = [
    "SELECT * FROM pragma_table_info('Customer')",
    "SELECT Name FROM Genre WHERE 'Customer' IN sqlite_master",
    "SELECT load_extension('x')",
    'SELECT * FROM (WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT x FROM c)',
]


@pytest.mark.parametrize('requete', DANGEREUSES.values(), ids=DANGEREUSES.keys())
def test_requete_dangereuse_refusee(requete):
    with pytest.raises(ValueError):
        executer_sql(requete)


@pytest.mark.parametrize('requete', CONTOURNEMENTS)
def test_contournement_refuse(requete):
    with pytest.raises(ValueError):
        executer_sql(requete)


def test_requete_legitime_acceptee():
    lignes = executer_sql(
        'SELECT c.Country, SUM(i.Total) AS ca FROM Invoice i '
        'JOIN Customer c ON c.CustomerId = i.CustomerId '
        'GROUP BY c.Country ORDER BY ca DESC LIMIT 3'
    )
    assert len(lignes) == 3
