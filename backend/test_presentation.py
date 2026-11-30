import unittest
from app import presentation

class PresentationTests(unittest.TestCase):
    def test_reference(self):
        raw='<h3>Title</h3><p>Text &amp; <a href="https://example.org">link</a>.</p><ul><li>Item</li></ul><script>alert(1)</script><img src="https://example.org">'
        original={'status':'ok','route':'selected_verbatim_reference','answer':raw,'citations':[{'source':'medlineplus'}],'evidence':[{'start':0,'end':len(raw)}]}
        result=presentation(original)
        self.assertEqual(result['answer'],raw)
        self.assertEqual(result['evidence'],original['evidence'])
        self.assertEqual(result['citations'],original['citations'])
        self.assertIn('Text & link.',result['display_answer'])
        self.assertIn('• Item',result['display_answer'])
        self.assertNotIn('<h3>',result['display_answer'])
        self.assertNotIn('alert(1)',result['display_answer'])
        self.assertNotIn('display_answer',original)
    def test_terminology(self):
        r=presentation({'status':'ok','route':'selected_verbatim_reference','answer':'ibuprofen','citations':[{'source':'rxnorm'}]})
        self.assertEqual(r['display_answer'],'ibuprofen')
        self.assertIn('terminology match only',r['display_note'])
    def test_glossary(self):
        r=presentation({'status':'ok','route':'educational_glossary','answer':'complete blood count'})
        self.assertEqual(r['display_answer'],'Complete blood count')
        self.assertEqual(r['answer'],'complete blood count')
    def test_abstain_unchanged(self):
        r={'status':'abstained','route':'guard','answer':'','detail':'No supported field'}
        self.assertEqual(presentation(r),r)

if __name__=='__main__':unittest.main()
