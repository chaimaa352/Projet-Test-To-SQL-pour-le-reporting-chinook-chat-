import pytest

from src.mcp_server import execute_sql, lister_tables, list_tables
from src.mcp_client import call_tool


def test_mcp_database_tools_expose_metadata_and_read_only_queries():
    schema = list_tables()
    assert 'Customer' in [table['name'] for table in schema['tables']]
    assert execute_sql('SELECT COUNT(*) AS n FROM Customer') == [{'n': 59}]
    assert lister_tables() == schema

    with pytest.raises(ValueError):
        execute_sql('DELETE FROM Customer')


def test_python_mcp_client_calls_local_server_over_stdio():
    assert call_tool('execute_sql', {'query': 'SELECT COUNT(*) AS n FROM Customer'}) == [
        {'n': 59}
    ]
