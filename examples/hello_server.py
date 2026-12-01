from mcp.server.fastmcp import FastMCP

mcp = FastMCP("hello")


@mcp.tool()
def say_hello(name: str) -> str:
    """Greet a person by name."""
    return f"Hello, {name}!"


if __name__ == "__main__":
    mcp.run()
