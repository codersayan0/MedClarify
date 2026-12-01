import unittest
from unittest.mock import Mock
from pathlib import Path
from multilingual import pipeline
from translation_engine import LocalTranslator, TranslationError
from response_logic import document_review
from localization import english_query

class Regression(unittest.TestCase):
    def call(self,text,lang='bn',task='auto',core=None,translator=None):
        core=core or Mock(return_value={'status':'ok','answer':'Diabetes is a disease.','citations':[]})
        translator=translator or Mock(provider='test')
        return pipeline({'text':text,'task':task,'response_language':lang},core,translator)
    def test_short_question_while_document_mode(self):
        core=Mock(return_value={'status':'ok','answer':'A disease.','citations':[]}); trans=Mock(provider='test');trans.translate.return_value='একটি রোগ।'
        r=self.call('ডায়াবেটিস কী?',task='document_review',core=core,translator=trans)
        self.assertEqual(r['status'],'ok');self.assertEqual(core.call_args.args[0]['task'],'reference_qa');self.assertEqual(core.call_args.args[0]['text'],'What is diabetes?');trans.translate.assert_called_once_with('A disease.','en','bn')
    def test_hindi_alias(self):self.assertEqual(english_query('मधुमेह क्या है?','hi'),'What is diabetes?')
    def test_alias_not_arbitrary(self):self.assertIsNone(english_query('আমার ডায়াবেটিস কী?','bn'))
    def test_long_document_with_scope_terms(self):
        src='A fictional report. No confirmed diagnosis was recorded. No medication was documented.'
        core=Mock(side_effect=lambda b:document_review(b['text']));t=Mock(provider='test')
        r=self.call(src,core=core,translator=t);self.assertEqual(core.call_args.args[0]['task'],'document_review');self.assertIn('No confirmed diagnosis',r['display_answer']);t.translate.assert_not_called()
    def test_ocr_source_unchanged(self):
        src='Fictional report\nHb: 142 | 130-170 | g/dL\nWBC: 6.2 cells/µL'
        core=Mock(side_effect=lambda b:document_review(b['text']));t=Mock(provider='test');r=self.call(src,task='document_review',core=core,translator=t)
        self.assertEqual(r['translation_status'],'partial_localization');self.assertIn('Hb: 142 | 130-170 | g/dL',r['display_answer']);self.assertNotIn('14.2',r['display_answer']);t.translate.assert_not_called()
    def test_clean_prose_translation(self):
        src='Fictional report. The sample was received. No confirmed diagnosis was recorded. '+('The report contains a fictional description of the recorded observations. '*3)
        core=Mock(side_effect=lambda b:document_review(b['text']));t=Mock(provider='test');t.translate.return_value='কাল্পনিক রিপোর্ট।'
        r=self.call(src,core=core,translator=t);self.assertEqual(r['display_answer'],'কাল্পনিক রিপোর্ট।');self.assertIn('No confirmed diagnosis',r['english_answer']);t.translate.assert_called_once_with(src.strip(),'en','bn')
    def test_prose_failure_retains_source(self):
        src='Fictional report. No confirmed diagnosis was recorded. '+('The report contains a fictional description of the recorded observations. '*3)
        core=Mock(side_effect=lambda b:document_review(b['text']));t=Mock(provider='test');t.translate.side_effect=TranslationError('Output limit reached')
        r=self.call(src,core=core,translator=t);self.assertEqual(r['translation_status'],'partial_localization');self.assertIn('No confirmed diagnosis',r['display_answer']);self.assertIn('Output limit reached',r['display_note'])
    def test_unknown_long_unmarked_rejected(self):
        core=Mock();r=self.call('Patient report. '+'Details. '*40,core=core);self.assertEqual(r['status'],'abstained');core.assert_not_called()
    def test_explicit_paragraph(self):
        core=Mock();t=Mock(provider='test');t.translate.return_value='কাল্পনিক রিপোর্ট।';r=self.call('Translate the following fictional medical paragraph into Bengali:\nFictional report.',core=core,translator=t);self.assertEqual(r['route'],'source_translation');core.assert_not_called()
    def test_truncation_retry(self):
        rt=Mock();rt.local_json.side_effect=[{'models':[{'name':'qwen3:0.6b','digest':'abc'}]},{'done':True,'done_reason':'length','message':{'content':'incomplete'}},{'done':True,'done_reason':'stop','message':{'content':'একটি রোগ।'}}]
        t=LocalTranslator(rt,{'model_digests':{'qwen3:0.6b':'abc'}},Path('.'));t.provider='ollama';self.assertEqual(t.translate('A disease.','en','bn'),'একটি রোগ।');self.assertEqual(rt.local_json.call_args.args[1]['options']['num_predict'],2048)
    def test_second_invalid_number_rejected(self):
        rt=Mock();rt.local_json.side_effect=[{'models':[{'name':'qwen3:0.6b','digest':'abc'}]}]+[{'done':True,'done_reason':'stop','message':{'content':'মান 50 mg।'}}]*2
        t=LocalTranslator(rt,{'model_digests':{'qwen3:0.6b':'abc'}},Path('.'));t.provider='ollama'
        with self.assertRaisesRegex(TranslationError,'segment 1/1'):t.translate('Value 5.0 mg.','en','bn')
    def test_failed_output_status(self):
        t=Mock(provider='test');t.translate.side_effect=TranslationError('Output limit reached');r=self.call('What is diabetes?',translator=t);self.assertEqual(r['translation_status'],'failed');self.assertEqual(r['english_fallback'],'Diabetes is a disease.')
if __name__=='__main__':unittest.main()
