"""Optional MCP server exposing a read-only BARI portfolio fixture.

Install with: pip install -e '.[mcp]'
Run: python -m bari_agentic_lab.adapters.mcp_server
"""
from __future__ import annotations


def create_server():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError("MCP server requires the optional 'mcp' extra") from exc

    server = FastMCP("bari-agentic-engineering-lab")

    @server.tool()
    def read_portfolio_status() -> dict:
        """Return a local, synthetic portfolio metadata fixture (read-only)."""
        return {
            "portfolio": "BARI Agentic Engineering",
            "projects": [
                "07-human-agent-control-plane",
                "08-secure-tool-gateway",
                "18-harness-engineering-lab",
                "27-long-horizon-agents",
            ],
            "source": "local fixture; no GitHub or production connection",
        }

    return server


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()
