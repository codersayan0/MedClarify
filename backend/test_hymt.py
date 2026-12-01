import unittest
from pathlib import Path
from unittest.mock import Mock
from translation_engine import LocalTranslator, TranslationError

class HYMTTests(unittest.TestCase):
    def translator(self, replies):
        runtime=Mock()
        runtime.local_json.side_effect=[{'models':[{'name':'medclarify-translator:latest','digest':'test'}]}]+replies
        t=LocalTranslator(runtime,{},Path('.')); t.provider='hymt'
        return t,runtime
    def response(self, text, reason='stop'):
        return {'done':True,'done_reason':reason,'message':{'content':text}}
    def test_bn(self):
        t,r=self.translator([self.response('একটি রোগ।')]); self.assertEqual(t.translate('A disease.','en','bn'),'একটি রোগ।'); self.assertEqual(r.local_json.call_args.args[1]['model'],'medclarify-translator:latest')
    def test_hi(self):
        t,_=self.translator([self.response('एक बीमारी।')]); self.assertEqual(t.translate('A disease.','en','hi'),'एक बीमारी।')
    def test_input(self):
        t,_=self.translator([self.response('A disease.')]); self.assertEqual(t.translate('একটি রোগ।','bn','en'),'A disease.')
    def test_retry(self):
        t,_=self.translator([self.response('wrong','length'),self.response('একটি রোগ।')]); self.assertEqual(t.translate('A disease.','en','bn'),'একটি রোগ।')
    def test_number_reject(self):
        t,_=self.translator([self.response('মান 50 mg।')]*2)
        with self.assertRaises(TranslationError): t.translate('Value 5.0 mg.','en','bn')
    def test_missing(self):
        r=Mock();r.local_json.return_value={'models':[]};t=LocalTranslator(r,{},Path('.'));t.provider='hymt'
        with self.assertRaisesRegex(TranslationError,'missing'):t.translate('A disease.','en','bn')
    def test_english_bypass(self):
        t,r=self.translator([]);self.assertEqual(t.translate('A disease.','en','en'),'A disease.');r.local_json.assert_not_called()
if __name__=='__main__': unittest.main()
