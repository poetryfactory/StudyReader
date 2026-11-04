"""MCP stdio 最小实现：仅向 stdout 写入 JSON-RPC，不混入日志。"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from reader_tools import TOOLS, call_tool

VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05']


def serve(audit=None):
    initialized = False
    ready = False
    for line in sys.stdin:
        request_id = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or request.get('jsonrpc') != '2.0':
                raise ValueError('无效的 JSON-RPC 请求')
            request_id = request.get('id')
            method = request.get('method')
            params = request.get('params', {})
            if method == 'notifications/initialized':
                ready = initialized
                continue
            if request_id is None:
                continue
            if method == 'initialize':
                version = params.get('protocolVersion')
                result = {'protocolVersion': version if version in VERSIONS else VERSIONS[0],
                          'capabilities': {'tools': {'listChanged': False}},
                          'serverInfo': {'name': 'study-reader', 'version': '1.0.0'}}
                initialized = True
            elif method == 'ping':
                result = {}
            elif not ready:
                response = {'jsonrpc': '2.0', 'id': request_id, 'error': {'code': -32002, 'message': '尚未完成初始化'}}
                print(json.dumps(response, ensure_ascii=False), flush=True)
                continue
            elif method == 'tools/list':
                result = {'tools': TOOLS}
            elif method == 'tools/call':
                try:
                    data = call_tool(params.get('name'), params.get('arguments', {}))
                    result = {'content': [{'type': 'text', 'text': json.dumps(data, ensure_ascii=False)}],
                              'structuredContent': data, 'isError': False}
                except (ValueError, TypeError, OSError) as exc:
                    result = {'content': [{'type': 'text', 'text': str(exc)}], 'isError': True}
            else:
                response = {'jsonrpc': '2.0', 'id': request_id, 'error': {'code': -32601, 'message': 'Method not found'}}
                print(json.dumps(response), flush=True)
                continue
            response = {'jsonrpc': '2.0', 'id': request_id, 'result': result}
            if audit:
                with Path(audit).open('a', encoding='utf-8') as f:
                    f.write(json.dumps({'at': datetime.now(timezone.utc).isoformat(),
                                        'request': request, 'response': response}, ensure_ascii=False)+'\n')
        except json.JSONDecodeError:
            response = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}
        except Exception as exc:
            response = {'jsonrpc': '2.0', 'id': request_id, 'error': {'code': -32602, 'message': str(exc)}}
        print(json.dumps(response, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit')
    serve(parser.parse_args().audit)
