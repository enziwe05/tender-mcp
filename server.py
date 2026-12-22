from mcp.server import MCPServer
from load_file import search_tenders

mcp = MCPServer("SA Tenders")


@mcp.tool()
def find_tenders(keyword: str, province: str, today: str) -> list:
    """Find open South African government tenders.

    keyword: word to look for in the description, e.g. "plumb" or "security".
    province: one of the 9 provinces, e.g. "Western Cape". National tenders are included.
    today: date as YYYY-MM-DD.
    """
    return search_tenders(keyword, province, today)


if __name__ == "__main__":
    mcp.run()