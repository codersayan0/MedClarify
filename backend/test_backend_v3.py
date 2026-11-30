import unittest, tempfile, base64, json, threading, urllib.request, shutil
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import Mock, patch
from app import presentation, ocr_image, Handler, State, prepare_image
from response_logic import document_review

class V3Tests(unittest.TestCase):
    def test_intro_only(self):
        raw='<h3>What is diabetes?</h3><p>First complete reference paragraph with sufficient text.</p><p>Second paragraph.</p><h3>What are the types?</h3><p>Later section.</p>'
        original={'status':'ok','route':'selected_verbatim_reference','answer':raw,'citations':[{'source':'medlineplus'}]}
        r=presentation(original,'What is diabetes?')
        self.assertIn('Second paragraph.',r['display_answer']); self.assertNotIn('Later section',r['display_answer']); self.assertEqual(r['answer'],raw);self.assertEqual(r['citations'],original['citations'])
        self.assertIn('Later section',presentation(original,'Explain diabetes')['display_answer'])
        self.assertIn('Later section',presentation(original,'What is asthma?')['display_answer'])
    def test_no_heading(self):
        raw='<p>A complete text.</p>'
        r=presentation(dict(status='ok',route='selected_verbatim_reference',answer=raw,citations=[{'source':'medlineplus'}]),'What is diabetes?')
        self.assertEqual(r['display_answer'],'A complete text.')
    def test_table_token_not_confirmed(self):
        r=document_review('Fictional report\nHb (Hemoglobin) 142 | 130-170 | g/dL\nRBC 49 | 4.5-5.9 | x108/uL')
        self.assertIn('Hb (Hemoglobin) — 142 (as transcribed',r['answer']);self.assertIn('unverified',r['answer']);self.assertNotIn('14.2',r['answer']);self.assertNotIn('Explicitly labeled results',r['answer'])
    def test_decimal_kept(self):
        r=document_review('Fictional report\nWBC 6.2 | 4.0-11.0 | x103/uL')
        self.assertIn('WBC — 6.2',r['answer']); self.assertIn('WBC 6.2 | 4.0-11.0 | x103/uL',r['answer'])
    def test_invalid_encoding(self):
        with self.assertRaises(ValueError):ocr_image('!bad','tesseract')
    def test_launch_failure(self):
        with patch('app.prepare_image',side_effect=lambda path:path), patch('app.subprocess.run',side_effect=OSError):
            with self.assertRaisesRegex(ValueError,'Cannot launch'):ocr_image(base64.b64encode(b'\x89PNG\r\n\x1a\nX').decode(),'tesseract')
    def test_http_ocr_error_json(self):
        state=State(Mock(),{},None,'tesseract'); srv=ThreadingHTTPServer(('127.0.0.1',0),Handler);srv.state=state
        t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
        try:
            url='http://127.0.0.1:'+str(srv.server_port)
            req=urllib.request.Request(url+'/api/ocr',data=json.dumps({'image':'!bad'}).encode(),headers={'Content-Type':'application/json','Origin':url})
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(req,timeout=5)
            self.assertEqual(e.exception.code,400); self.assertIn('error',json.loads(e.exception.read()))
        finally:srv.shutdown();srv.server_close();t.join()
if __name__=='__main__':unittest.main()
