EXAMPLES = [
    ('Quels sont les noms des genres ?', 'SELECT Name FROM Genre ORDER BY GenreId LIMIT 100'),
    ('Afficher cinq factures et le nom de leur client.', 'SELECT i.InvoiceId, c.FirstName, c.LastName FROM Invoice i JOIN Customer c ON c.CustomerId=i.CustomerId ORDER BY i.InvoiceId LIMIT 5'),
    ('Quels sont les trois pays ayant le plus de clients ?', 'SELECT Country, COUNT(*) AS clients FROM Customer GROUP BY Country ORDER BY clients DESC, Country LIMIT 3'),
]

def build_prompt(schema: str, version: str, instructions: str) -> str:
    """V1 sans exemple ; V2 avec exactement trois exemples vérifiés."""
    if version not in ('v1', 'v2'):
        raise ValueError('Version de prompt inconnue')
    prompt = ('You translate French sales questions into SQLite SQL. Return only one SELECT '
              'statement, at most 100 rows. Use only the schema below. Never invent columns. '
              'Revenue is SUM(Invoice.Total), or SUM(InvoiceLine.UnitPrice*Quantity) for line details. '
              'Do not sum invoice totals after joining invoice lines. Explain briefly in French.\n'
              + schema + '\n' + instructions)
    if version == 'v2':
        prompt += '\nExamples:\n' + '\n'.join(f'Question: {q}\nSQL: {sql}' for q, sql in EXAMPLES)
    return prompt
