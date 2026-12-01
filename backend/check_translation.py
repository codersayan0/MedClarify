"""Run actual local multilingual smoke checks; no patient data, no network service."""
import json
from app import setup, default_root, State

def main():
    root=default_root().resolve()
    engine, report, runtime=setup(root)
    state=State(engine,report,runtime,None,root)
    cases=[('BN question → EN','ডায়াবেটিস কী?','en','auto'),('HI question → EN','मधुमेह क्या है?','en','auto'),('English definition → BN','What is diabetes?','bn','auto'),('English definition → HI','What is asthma?','hi','auto'),('BN glossary','CBC','bn','auto'),('Source paragraph → BN','Fictional report. The sample was collected 3 days ago. The report contains no confirmed diagnosis.','bn','translation'),('Source paragraph → HI','Fictional report. The sample was collected 3 days ago. The report contains no confirmed diagnosis.','hi','translation')]
    print('Translator:',state.translator.provider)
    for name,text,lang,task in cases:
        try:
            r=state.chat(dict(text=text,task=task,response_language=lang))
            print(json.dumps(dict(case=name,status=r.get('status'),route=r.get('route'),translation_status=r.get('translation_status'),detail=r.get('detail'),seconds=r.get('seconds'),answer=r.get('display_answer',r.get('answer')),english_fallback=r.get('english_fallback')),ensure_ascii=False),flush=True)
        except Exception as exc:
            print(json.dumps({'case':name,'error':type(exc).__name__,'detail':str(exc)},ensure_ascii=False),flush=True)
    print('Inspect every output against its source. A successful technical check is not evidence of clinical translation accuracy.')
if __name__=='__main__':main()
