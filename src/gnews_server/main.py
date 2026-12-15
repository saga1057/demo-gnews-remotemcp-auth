import contextlib
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mcp.server.transport_security import TransportSecuritySettings

from auth import AuthMiddleware
from config import settings
from gnews import mcp as gnews_mcp_server
import json

@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    async with gnews_mcp_server.session_manager.run():
        yield

app = FastAPI(lifespan=lifespan)

#Tunnel Transport Security
#Taken from: https://mcpplaygroundonline.com/blog/mcp-localhost-cors-connection-refused#host
security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["127.0.0.1:*", "localhost:*", "https://demo-gnews-remotemcp-auth-enn2.onrender.com"],
    allowed_origins=["http://127.0.0.1:*", "http://localhost:*"],
)

# #CORS Middleware
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"], #["*"] only for dev
#     allow_credentials=True,
#     allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
#     allow_headers=["*"]
# )

# MCP well-known endpoint
@app.get("/.well-known/oauth-protected-resource/mcp")
async def oauth_protected_resource_metadata():
    """
    OAuth 2.0 Protected Resource Metadata endpoint for MCP client discovery.
    Required by the MCP specification for authorization server discovery.
    """
    response = json.loads(settings.METADATA_JSON_RESPONSE)
    return response

# Create and mount the MCP server with authentication
# mcp_server = gnews_mcp_server.streamable_http_app() #CORS Middleware
mcp_server = gnews_mcp_server.streamable_http_app(transport_security=security) #Tunnel Transport Security
app.add_middleware(AuthMiddleware)
app.mount("/", mcp_server)

def main():
    """Main entry point for the MCP server."""
    uvicorn.run(app, host="0.0.0.0", port=settings.PORT, log_level="debug")

if __name__ == "__main__":
    main()