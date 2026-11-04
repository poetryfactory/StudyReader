"""验证真实文件边界、页码与 MCP 协议，不用虚构模型输出替代集成运行。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reader_tools as t

DOC = 'Vibe-Coding-Course.pdf'


class ReaderTests(unittest.TestCase):
    def test_document_inventory(self):
        doc = next(x for x in t.list_documents()['documents'] if x['document']==DOC)
        self.assertEqual(doc['pages'], 139)

    def test_search_and_read_agree(self):
        result = t.search_pdf(DOC, 'MCP')
        self.assertIn(37, [x['page'] for x in t.search_pdf(DOC, 'MCP', 8)['hits']])
        self.assertGreater(result['total_hits'], 0)
        self.assertIn('Host', t.read_pages(DOC,37)['pages'][0]['text'])

    def test_missing_keyword(self):
        self.assertEqual(t.search_pdf(DOC,'不存在的检索词xyz')['hits'], [])

    def test_english_word_boundary(self):
        self.assertEqual(t.search_pdf(DOC,'rag')['hits'], [])

    def test_page_boundaries(self):
        for start,end in [(0,1),(1,8),(140,140),(5,4),(True,1)]:
            with self.assertRaises(ValueError):t.read_pages(DOC,start,end)

    def test_path_traversal(self):
        for name in ['../README.md',r'..\README.md','missing.pdf']:
            with self.assertRaises(ValueError):t.document_path(name)

    def test_strict_arguments(self):
        with self.assertRaises(ValueError):t.call_tool('search_pdf',{'document':DOC,'question':'MCP'})
        with self.assertRaises(ValueError):t.call_tool('shell',{})

    def test_note_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(t,'NOTES',Path(temp)):
            first=t.save_study_note('review','概念笔记',DOC,[37,36])
            second=t.save_study_note('review','另一份笔记',DOC,[37])
            self.assertNotEqual(first['path'],second['path'])
            self.assertEqual((Path(temp)/'review.md').read_text(encoding='utf-8').count('概念笔记'),1)
            with self.assertRaises(ValueError):t.save_study_note('../bad','x',DOC,[1])
            with self.assertRaises(ValueError):t.save_study_note('bad','x',DOC,[140])

    def test_stdio_lifecycle_and_error_recovery(self):
        messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},
                  {'jsonrpc':'2.0','method':'notifications/initialized'},
                  {'jsonrpc':'2.0','id':2,'method':'tools/list'},
                  {'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'read_pages','arguments':{'document':DOC,'start_page':0}}},
                  {'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'read_pages','arguments':{'document':DOC,'start_page':37}}}]
        proc=subprocess.run([sys.executable,str(t.ROOT/'mcp_server.py')],input='\n'.join(map(json.dumps,messages))+'\n',
                            text=True,encoding='utf-8',capture_output=True,timeout=40)
        self.assertEqual(proc.returncode,0,proc.stderr)
        results=[json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual(len(results),4)
        self.assertEqual(len(results[1]['result']['tools']),4)
        self.assertTrue(results[2]['result']['isError'])
        self.assertFalse(results[3]['result']['isError'])


if __name__=='__main__':unittest.main(verbosity=2)
