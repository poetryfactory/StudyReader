"""本地阅读界面：PDF、搜索、页码原文、模型问答和运行轨迹。"""
from datetime import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import argparse
import json
import mimetypes
import threading
from urllib.parse import urlparse, parse_qs, unquote
from reader_tools import ROOT, LIBRARY, NOTES, list_documents, search_pdf, read_pages, document_path
from run_agent import run

LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send(self, data, content_type='application/json; charset=utf-8', status=200):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path in ('/', '/index.html'):
                return self.send((ROOT/'web/index.html').read_bytes(), 'text/html; charset=utf-8')
            if url.path == '/api/documents':
                return self.send(list_documents())
            if url.path == '/api/search':
                return self.send(search_pdf(query['document'], query['query']))
            if url.path == '/api/pages':
                return self.send(read_pages(query['document'], int(query['page'])))
            if url.path == '/api/runs':
                items = []
                for path in sorted((ROOT/'evidence').glob('*/status.json'), reverse=True):
                    meta = json.loads(path.read_text(encoding='utf-8'))
                    folder = path.parent
                    meta['question'] = (folder/'question.txt').read_text(encoding='utf-8')
                    answer = folder/'answer.md'
                    meta['answer'] = answer.read_text(encoding='utf-8') if answer.exists() else ''
                    audit = folder/'mcp.jsonl'
                    meta['trace'] = [json.loads(line) for line in audit.read_text(encoding='utf-8').splitlines()] if audit.exists() else []
                    items.append(meta)
                return self.send({'runs': items})
            if url.path == '/api/notes':
                return self.send({'notes': [{'name': p.name, 'content': p.read_text(encoding='utf-8')} for p in sorted(NOTES.glob('*.md'))]})
            if url.path.startswith('/pdf/'):
                return self.send(document_path(unquote(url.path[5:])).read_bytes(), 'application/pdf')
            if url.path.startswith('/note/'):
                name = unquote(url.path[6:])
                if Path(name).name != name or not name.endswith('.md'):
                    raise ValueError('笔记文件名无效')
                return self.send((NOTES/name).read_bytes(), 'text/markdown; charset=utf-8')
            return self.send({'error': '未找到'}, status=404)
        except (ValueError, KeyError, OSError) as exc:
            return self.send({'error': str(exc)}, status=400)

    def do_POST(self):
        # 禁止跨站触发本地模型调用；不提供外网监听和任意文件路径操作。
        if self.headers.get('Origin') != f'http://{self.headers.get("Host")}':
            return self.send({'error': '仅接受本地页面请求'}, status=403)
        length = int(self.headers.get('Content-Length', '0'))
        try:
            if self.path == '/api/upload':
                if not 1 <= length <= 40*1024*1024:
                    raise ValueError('文件必须小于 40 MB')
                name = unquote(self.headers.get('X-Filename', ''))
                if Path(name).name != name or not name.lower().endswith('.pdf') or len(name) > 100 or any(c in name for c in ':*?"<>|'):
                    raise ValueError('仅支持 PDF 文件名')
                content = self.rfile.read(length)
                if not content.startswith(b'%PDF-'):
                    raise ValueError('文件不是 PDF')
                with (LIBRARY/name).open('xb') as f:
                    f.write(content)
                return self.send({'uploaded': name})
            if self.path == '/api/ask':
                if not 1 <= length <= 12000:
                    raise ValueError('问题过长')
                question = json.loads(self.rfile.read(length))['question']
                if not isinstance(question, str) or not question.strip() or len(question) > 2000:
                    raise ValueError('请输入 1 至 2000 字的问题')
                if not LOCK.acquire(blocking=False):
                    return self.send({'error': '已有问题正在处理'}, status=409)
                run_id = datetime.now().strftime('run-%Y%m%d-%H%M%S-%f')
                def task():
                    try:
                        run(question, run_id)
                    finally:
                        LOCK.release()
                threading.Thread(target=task, daemon=True).start()
                return self.send({'run_id': run_id}, status=202)
            return self.send({'error': '未找到'}, status=404)
        except (ValueError, KeyError, OSError) as exc:
            return self.send({'error': str(exc)}, status=400)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    port = parser.parse_args().port
    print(f'StudyReader 已启动：http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
