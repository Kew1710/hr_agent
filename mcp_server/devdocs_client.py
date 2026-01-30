"""HTTP клиент для работы с DevDocs API"""

import re
import httpx
from typing import Optional, List, Dict, Any
from bs4 import BeautifulSoup
import html2text


class DevDocsClient:
    """Клиент для работы с DevDocs сервером"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:9292"):
        self.base_url = base_url.rstrip("/")
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json, text/html, */*",
        }
        self.client = httpx.Client(timeout=5.0, headers=headers, follow_redirects=True)
    
    def list_docs(self) -> List[Dict[str, Any]]:
        """Получить список доступных документаций"""
        try:
            response = self.client.get(f"{self.base_url}/docs.json")
            response.raise_for_status()
            data = response.json()
            if isinstance(data, list):
                return data
            elif isinstance(data, dict):
                return [data] if data else []
            return []
        except Exception:
            return []
    
    def find_doc_slug(self, base_name: str) -> Optional[str]:
        """Находит slug документации по базовому имени (выбирает последнюю версию)"""
        docs = self.list_docs()
        base_name_lower = base_name.lower()
        matching_docs = [
            doc for doc in docs
            if doc.get("slug", "").lower().startswith(base_name_lower + "~") or 
               doc.get("slug", "").lower() == base_name_lower
        ]
        
        if not matching_docs:
            return None
        
        if len(matching_docs) > 1:
            def get_sort_key(doc):
                slug = doc.get("slug", "")
                if "~" in slug:
                    try:
                        parts = slug.split("~")[1].split(".")
                        return tuple(int(p) for p in parts)
                    except:
                        return (0,)
                return (0,)
            matching_docs.sort(key=get_sort_key, reverse=True)
        
        return matching_docs[0].get("slug")
    
    def get_index(self, slug: str) -> Dict[str, Any]:
        """Получить индекс документации"""
        try:
            response = self.client.get(f"{self.base_url}/docs/{slug}/index.json")
            response.raise_for_status()
            return response.json()
        except Exception:
            return {}
    
    def search_docs(self, slug: str, query: str, include_content: bool = False) -> List[Dict[str, Any]]:
        """Поиск по документации с ранжированием по релевантности"""
        index = self.get_index(slug)
        if not index:
            return []
        
        # Извлекаем entries из разных форматов индекса
        entries = []
        if isinstance(index, list):
            entries = index
        elif isinstance(index, dict):
            if "entries" in index:
                entries = index["entries"]
            elif "types" in index:
                for type_entries in index.get("types", {}).values():
                    if isinstance(type_entries, list):
                        entries.extend(type_entries)
        
        # Извлекаем ключевые слова
        stop_words = {"в", "на", "для", "как", "что", "python", "the", "a", "an", "in", "on", "for"}
        words = re.findall(r'\b\w+\b', query.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 2] or [query.lower()]
        
        results_with_scores = []
        for entry in entries:
            name = entry.get("name", "").lower()
            path = entry.get("path", "").lower()
            
            score = 0
            matched = 0
            for keyword in keywords:
                if keyword in name:
                    score += 3
                    matched += 1
                elif keyword in path:
                    score += 1
                    matched += 1
            
            if matched == len(keywords) and matched > 0:
                score *= 2
            
            if score > 0:
                results_with_scores.append((entry, score))
        
        results_with_scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for entry, _ in results_with_scores[:10]:
            result = {"name": entry.get("name", ""), "path": entry.get("path", ""), "type": entry.get("type", "")}
            if include_content:
                result["content"] = self.get_content(slug, entry.get("path", ""))
            results.append(result)
        
        return results
    
    def get_content(self, slug: str, path: str) -> str:
        """Получить контент страницы в Markdown"""
        clean_path = path.split("#")[0] if "#" in path else path
        if clean_path and not clean_path.endswith(".html") and not clean_path.endswith("/"):
            clean_path = clean_path + ".html"
        if clean_path.startswith("/"):
            clean_path = clean_path[1:]
        
        try:
            response = self.client.get(f"{self.base_url}/docs/{slug}/{clean_path}")
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            for script in soup(["script", "style"]):
                script.decompose()
            
            converter = html2text.HTML2Text()
            converter.ignore_links = False
            return converter.handle(str(soup))
        except Exception:
            return ""
