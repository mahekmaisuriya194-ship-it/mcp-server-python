from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, Receive, Scope, Send
import hmac
import os

MCP_API_TOKEN = os.environ.get("MCP_API_TOKEN")
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")

mcp = FastMCP(
    "google-ads-demo-mcp",
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=bool(RENDER_EXTERNAL_HOSTNAME),
        allowed_hosts=[RENDER_EXTERNAL_HOSTNAME] if RENDER_EXTERNAL_HOSTNAME else [],
    ),
)

@mcp.tool()
def get_demo_campaigns() -> list[dict]:
    """Return synthetic Google Ads campaign data for portfolio demonstrations only."""
    return [
        {
            "campaign_name": "DEMO - Search Campaign",
            "impressions": 12000,
            "clicks": 480,
            "cost": 2400,
            "conversions": 24,
            "data_source": "DEMO DATA - synthetic, not real Google Ads",
        },
        {
            "campaign_name": "DEMO - Display Campaign",
            "impressions": 18000,
            "clicks": 360,
            "cost": 1800,
            "conversions": 12,
            "data_source": "DEMO DATA - synthetic, not real Google Ads",
        },
        {
            "campaign_name": "DEMO - Shopping Campaign",
            "impressions": 9000,
            "clicks": 540,
            "cost": 2700,
            "conversions": 30,
            "data_source": "DEMO DATA - synthetic, not real Google Ads",
        },
    ]

@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> Response:
    return JSONResponse({"status": "ok"})

class BearerAuthMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or scope["path"] == "/health":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        auth = headers.get(b"authorization", b"").decode()
        if MCP_API_TOKEN and hmac.compare_digest(
            auth, f"Bearer {MCP_API_TOKEN}"
        ):
            await self.app(scope, receive, send)
            return

        response = JSONResponse(
            {
                "jsonrpc": "2.0",
                "error": {"code": -32001, "message": "Unauthorized"},
                "id": None,
            },
            status_code=401,
        )
        await response(scope, receive, send)

def create_app():
    app = mcp.streamable_http_app()
    if MCP_API_TOKEN:
        app.add_middleware(BearerAuthMiddleware)
    return app

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(create_app(), host="0.0.0.0", port=port)
