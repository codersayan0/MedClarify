import unittest
from unittest.mock import Mock, patch
from app import State
from bengali_support import handle
from bengali_paragraph import checks

DISCHARGE='Bengali:\nFictional discharge instructions — For Testing Only\n\nThe patient has been discharged from the hospital after completing the prescribed treatment. Rest for 3 days. Keep the wound clean and dry. Take Medicine A 5.0 mg by mouth twice daily for 5 days. Do not stop the prescribed medication. Return immediately if fever goes above 102°F. Attend follow-up in 7 days.'
REPORT='Translate the following fictional medical report into simple Bengali:\n\nA 42-year-old male patient visited the hospital with complaints of weakness, mild fever, headache, and loss of appetite for the past 4 days. His blood pressure was 120/80 mmHg, heart rate was 78 bpm, body temperature was 100.4°F, and oxygen saturation was 98%. The Complete Blood Count (CBC) report showed hemoglobin (Hb) of 12.8 g/dL, White Blood Cell (WBC) count of 8,500 cells/µL, and platelet count of 240,000 cells/µL. The ECG showed normal sinus rhythm. No significant abnormality was observed in the chest X-ray. No confirmed diagnosis was recorded. The doctor advised the patient to attend a follow-up appointment after 7 days.\n\nFictional report — For Testing Only.'
class ParagraphTests(unittest.TestCase):
    def test_discharge_full(self):
        r=handle(DISCHARGE);self.assertEqual(r['status'],'ok');self.assertEqual(r['instruction_count'],7);self.assertIn('5.0 mg',r['answer']);self.assertIn('দিনে দুইবার',r['answer'])
    def test_full_report(self):
        r=handle(REPORT);self.assertEqual(r['status'],'ok');self.assertEqual(r['instruction_count'],7);self.assertIn('অস্বাভাবিকতা দেখা যায়নি',r['answer']);self.assertIn('কোনো নিশ্চিত রোগনির্ণয়',r['answer'])
        for pair in r['instruction_pairs']:self.assertTrue(checks(pair['source'],pair['bengali']))
    def test_variant(self):
        r=handle(REPORT.replace('42-year-old male','35-year-old female').replace('4 days','6 days').replace('120/80','118/76').replace('12.8','13.6'))
        self.assertEqual(r['status'],'ok');self.assertIn('35 বছর',r['answer']);self.assertIn('118/76 mmHg',r['answer']);self.assertIn('13.6 g/dL',r['answer'])
    def test_routes_first(self):
        engine=Mock();state=State(engine,{},None,None)
        self.assertEqual(state.chat({'text':REPORT,'task':'document_review'})['route'],'bengali_rule_rewrite');engine.route.assert_not_called()
    def test_unmarked(self):self.assertEqual(handle('Translate this report into Bengali: A patient visited a hospital.')['status'],'abstained')
    def test_unknown_sentence(self):self.assertEqual(handle(REPORT.replace('weakness','unrecognized symptom'))['status'],'abstained')
    def test_numbers(self):self.assertFalse(checks('Hb 12.8 g/dL','হিমোগ্লোবিন 128 g/dL'))
    def test_units(self):self.assertFalse(checks('5 mg','5 mL'))
    def test_optional_draft(self):
        transport=Mock(side_effect=[{'models':[{'name':'qwen3:0.6b','digest':'test'}]},{'done':True,'done_reason':'stop','message':{'content':'কাল্পনিক নথিতে 4টি বাক্য আছে।'}}])
        r=handle('Bengali:\nFictional report\nThe fictional document contains 4 sentences.',transport,'test',True)
        self.assertEqual(r['route'],'bengali_model_draft');self.assertFalse(r['translation_verified']);self.assertIn('Source:',r['answer'])
    def test_draft_mismatch(self):
        transport=Mock(side_effect=[{'models':[{'name':'qwen3:0.6b','digest':'test'}]},{'done':True,'done_reason':'stop','message':{'content':'কাল্পনিক নথিতে 40টি বাক্য আছে।'}}])
        r=handle('Bengali:\nFictional report\nThe fictional document contains 4 sentences.',transport,'test',True);self.assertEqual(r['status'],'abstained');self.assertEqual(r['answer'],'')
    def test_draft_dose(self):
        transport=Mock();r=handle('Bengali:\nFictional discharge instructions\nTake unknown medicine 10 mg daily.',transport,'test',True);self.assertEqual(r['status'],'abstained');transport.assert_not_called()
    def test_draft_digest(self):
        transport=Mock(return_value={'models':[{'name':'qwen3:0.6b','digest':'wrong'}]});r=handle('Bengali:\nFictional report\nThe fictional document contains 4 sentences.',transport,'test',True);self.assertEqual(r['status'],'abstained');self.assertEqual(transport.call_count,1)
