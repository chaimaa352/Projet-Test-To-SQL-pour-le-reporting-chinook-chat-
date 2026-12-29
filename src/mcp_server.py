"""MCP stdio server exposing the existing read-only Chinook tools."""
from mcp.server.fastmcp import FastMCP
from src.tools import executer_sql, lister_tables

mcp = FastMCP('text2sql-local')


@mcp.tool()
def list_tables() -> dict:
    """List database tables, columns, primary keys, and foreign keys."""
    return lister_tables()


@mcp.tool()
def execute_sql(query: str) -> list[dict]:
    """Run one read-only SELECT query against Chinook, capped at 100 rows."""
    return executer_sql(query)


def main() -> None:
    mcp.run(transport='stdio')


if __name__ == '__main__':
    main()
