"""Read timing records only. Do not copy game session arguments or full logs."""
import argparse, csv, re, sys
from pathlib import Path
def records(stream):
    for line_no, text in enumerate(stream,1):
        m=re.search(r'\[nfsw-frame\] (dxmt|wine|native) n=(\d+) (.+)', text)
        if not m: continue
        fields=dict(re.findall(r'(\w+)=(\d+x\d+|\d+)',m[3]))
        def ms(key):return int(fields[key])/1000
        try:
            dx=m[1]=='dxmt'
            yield [line_no,m[1],int(m[2]),fields['bb'],int(fields['aaType']) if m[1]!='native' or fields['aaType']!='0' or fields['bbSamples']!='0' else '',
                   int(fields['bbSamples']) if dx or (m[1]=='native' and fields['bbSamples']!='0') else '',int(fields['fps10'])/10,
                   ms('meanUs'),int(fields['p95Ms']),int(fields['p99Ms']),ms('maxUs'),
                   int(fields['over50']),ms('presentUs'),ms('outsideUs'),
                   ms('syncUs') if dx else '',ms('waitUs') if dx else '',ms('worstPresentUs'),
                   fields.get('within60',''),fields.get('over20',''),fields.get('over33','')]
        except (KeyError,ValueError):
            print(f'Incomplete record on line {line_no}',file=sys.stderr)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('log',type=Path)
    args=p.parse_args()
    out=csv.writer(sys.stdout)
    out.writerow('line backend frames backbuffer aa_type bb_samples fps mean_ms p95_ms p99_ms max_ms over_50ms present_ms outside_ms sync_ms wait_ms worst_present_ms within_60_budget over_20ms over_33_33ms'.split())
    count=0
    with args.log.open('r',encoding='utf-8-sig',errors='replace') as f:
        for record in records(f):
            out.writerow(record)
            count+=1
    if not count:sys.exit('No completed [nfsw-frame] windows found.')
