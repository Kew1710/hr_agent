"""MCP клиент для работы с DevDocs"""

import sys
from typing import Optional, List, Dict, Any
from pathlib import Path


class MCPClient:
    """Клиент для взаимодействия с DevDocs"""
    
    def __init__(self, server_script: Optional[str] = None):
        if server_script is None:
            server_script = Path(__file__).parent.parent.parent / "mcp_server" / "server.py"
        
        self.server_script = Path(server_script)
        
        mcp_path = Path(__file__).parent.parent.parent / "mcp_server"
        if str(mcp_path) not in sys.path:
            sys.path.insert(0, str(mcp_path))
        
        from devdocs_client import DevDocsClient
        self.client = DevDocsClient()
    
    def list_docs(self) -> List[Dict[str, Any]]:
        return self.client.list_docs()
    
    def find_doc_slug(self, base_name: str) -> Optional[str]:
        return self.client.find_doc_slug(base_name)
    
    def search_docs(self, slug: str, query: str, include_content: bool = False) -> List[Dict[str, Any]]:
        return self.client.search_docs(slug, query, include_content)
    
    def get_content(self, slug: str, path: str) -> str:
        return self.client.get_content(slug, path)
