"""Deterministic crossed synthetic fixture."""
from shortcut_audit import ROOT,FIELDS,csv


def generate():
    folder = ROOT/'example'
    folder.mkdir(exist_ok=True)
    with (folder/'shortcut_runs.csv').open('w',encoding='utf8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(FIELDS)
        for j,model in enumerate(('Model_Alpha','Model_Beta')):
            for v,variant in enumerate(('RAW','CLEAN_ID','CLEAN_ALL')):
                for i in range(40):
                    cue = 'NEWS' if i<20 else 'PROMO'
                    gold = 'ACBD'[i%4]
                    auto = gold
                    if v==0 and i in (5,24)[:1+j]:
                        auto = 'U'
                    if v:
                        high = i<20
                        if v==1 and i%10==(1 if high else 0)+2*j:
                            high = not high
                        if high!=(gold in 'AB'):
                            auto = 'AB'[j] if high else 'CD'[j]
                    w.writerow([f'{j}-{v}-{i}',f'P{i:02}',model,variant,gold,auto,cue,i//10%2,'SYNTHETIC'])


if __name__=='__main__':
    generate()
