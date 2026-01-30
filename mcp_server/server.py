"""MCP Server для DevDocs"""

import asyncio
from mcp.server import Server
from mcp.types import Tool, TextContent
from devdocs_client import DevDocsClient


class DevDocsMCPServer:
    """MCP сервер для доступа к DevDocs"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:9292"):
        """
        Инициализация MCP сервера
        
        Args:
            base_url: Базовый URL DevDocs
        """
        self.server = Server("devdocs")
        self.client = DevDocsClient(base_url)
        self._setup_tools()
    
    def _setup_tools(self):
        """Настройка инструментов MCP"""
        
        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """Список доступных инструментов"""
            return [
                Tool(
                    name="list_docs",
                    description="Получить список доступных документаций",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                    }
                ),
                Tool(
                    name="search_docs",
                    description="Поиск по документации",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "slug": {
                                "type": "string",
                                "description": "Slug документации (например, python~3.14)"
                            },
                            "query": {
                                "type": "string",
                                "description": "Поисковый запрос"
                            },
                            "include_content": {
                                "type": "boolean",
                                "description": "Включать ли контент страниц",
                                "default": False
                            }
                        },
                        "required": ["slug", "query"]
                    }
                ),
                Tool(
                    name="get_content",
                    description="Получить контент страницы",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "slug": {
                                "type": "string",
                                "description": "Slug документации"
                            },
                            "path": {
                                "type": "string",
                                "description": "Путь к странице"
                            }
                        },
                        "required": ["slug", "path"]
                    }
                ),
                Tool(
                    name="find_doc_slug",
                    description="Найти slug документации по базовому имени",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "base_name": {
                                "type": "string",
                                "description": "Базовое имя (например, python)"
                            }
                        },
                        "required": ["base_name"]
                    }
                ),
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict) -> list[TextContent]:
            """Вызов инструмента"""
            if name == "list_docs":
                docs = self.client.list_docs()
                return [TextContent(
                    type="text",
                    text=str(docs)
                )]
            
            elif name == "search_docs":
                slug = arguments.get("slug")
                query = arguments.get("query")
                include_content = arguments.get("include_content", False)
                
                results = self.client.search_docs(slug, query, include_content)
                return [TextContent(
                    type="text",
                    text=str(results)
                )]
            
            elif name == "get_content":
                slug = arguments.get("slug")
                path = arguments.get("path")
                
                content = self.client.get_content(slug, path)
                return [TextContent(
                    type="text",
                    text=content
                )]
            
            elif name == "find_doc_slug":
                base_name = arguments.get("base_name")
                slug = self.client.find_doc_slug(base_name)
                return [TextContent(
                    type="text",
                    text=slug or ""
                )]
            
            else:
                raise ValueError(f"Unknown tool: {name}")
    
    async def run(self):
        """Запуск сервера"""
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                self.server.create_initialization_options()
            )


if __name__ == "__main__":
    server = DevDocsMCPServer()
    asyncio.run(server.run())

