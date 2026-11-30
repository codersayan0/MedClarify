"""Reversible opt-in cleanup. Run from project root or pass --root. No deletion."""
import argparse, json, shutil, sys
from pathlib import Path
from datetime import datetime
from medclarify_v2 import root, sha, write_json

# Exact paths visible in the provided tree. Optional only; user chooses each group.
GROUPS={
 'audio': ['datasets/raw/doctor_patient_chat/*.mp3'],
 'handwriting': ['datasets/evaluation/handwritten_prescriptions','datasets/evaluation/handwritten_prescription_bd'],
 'bills': ['datasets/evaluation/noisy_medical_ocr/Data/bills','datasets/evaluation/noisy_medical_ocr/Data/medical_bills_ground_truth.csv'],
 'db_scripts': ['datasets/reference/rxnorm/scripts/mysql','datasets/reference/rxnorm/scripts/oracle'],
 'translation': ['datasets/raw/translation'],
 # Reviews and all original source files are otherwise protected.
}

def plan(r,groups):
    out=[]
    for group in groups:
        for pattern in GROUPS[group]:
            for p in sorted(r.glob(pattern)):
                if p.is_symlink() or not p.resolve().is_relative_to(r.resolve()): raise RuntimeError('Unsafe path: '+str(p))
                if p.is_dir() and any(q.is_symlink() or not q.resolve().is_relative_to(r.resolve()) for q in p.rglob('*')): raise RuntimeError('Unsafe descendant: '+str(p))
                out.append((group,p))
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--root'); ap.add_argument('--groups',nargs='+',choices=GROUPS,default=[]); ap.add_argument('--apply',action='store_true'); ap.add_argument('--restore',type=Path); args=ap.parse_args(); r=root(args.root)
    if args.restore:
        manifest=args.restore.resolve(); archive_root=r/'cleanup_archive'
        if not manifest.is_relative_to(archive_root.resolve()) or manifest.name!='manifest.json': raise ValueError('Choose manifest.json under project cleanup_archive.')
        data=json.loads(manifest.read_text(encoding='utf-8')); items=data['items']
        allowed={p.relative_to(r).as_posix() for _,p in plan(r,[])}  # path verification below, no current presence needed
        import fnmatch
        for item in items:
            rel=Path(item['relative']); group=item['group']; src=manifest.parent/'files'/rel; dst=r/rel
            if group not in GROUPS or not any(fnmatch.fnmatch(rel.as_posix(),pattern) for pattern in GROUPS[group]) or rel.is_absolute() or '..' in rel.parts or not dst.resolve().is_relative_to(r.resolve()) or not src.resolve().is_relative_to(manifest.parent.resolve()): raise ValueError('Invalid restore path')
            if dst.exists() or not src.exists(): raise FileExistsError('Restore conflict/missing archive: '+str(dst))
            if src.is_file() and item.get('sha256') and sha(src)!=item['sha256']: raise RuntimeError('Archive checksum mismatch')
        if not args.apply:
            print('Restore dry run:',*[x['relative'] for x in items],sep='\n'); return
        for item in items:
            rel=Path(item['relative']); dst=r/rel; dst.parent.mkdir(parents=True,exist_ok=True); shutil.move(str(manifest.parent/'files'/rel),str(dst))
        print('Restored',len(items),'paths.'); return
    groups=args.groups or list(GROUPS); entries=plan(r,groups); print('Dry run' if not args.apply else 'Archive mode')
    for group,p in entries:
        size=p.stat().st_size if p.is_file() else sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
        print(f'{group:12} {size/2**20:10.2f} MiB  {p.relative_to(r)}')
    if not args.apply: print('Nothing moved. Choose --groups explicitly before --apply.'); return
    if not args.groups: raise ValueError('Explicit --groups required with --apply.')
    if not entries: print('No files to move.'); return
    dest=r/'cleanup_archive'/datetime.now().strftime('%Y%m%d_%H%M%S_%f'); dest.mkdir(parents=True); items=[]
    # Write the manifest before and after every move; no overwrite or permanent deletion.
    for group,p in entries:
        rel=p.relative_to(r); target=dest/'files'/rel; target.parent.mkdir(parents=True,exist_ok=True)
        item={'group':group,'relative':rel.as_posix(),'sha256':sha(p) if p.is_file() else None,'state':'planned'}; items.append(item); write_json(dest/'manifest.json',{'items':items})
        shutil.move(str(p),str(target)); item['state']='moved'; write_json(dest/'manifest.json',{'items':items})
    print('Archived:',dest,'\nTo recover: --restore "'+str(dest/'manifest.json')+'" --apply')
if __name__=='__main__': main()
