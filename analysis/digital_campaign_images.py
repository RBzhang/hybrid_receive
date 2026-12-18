"""Read-only full-frame digital REDS analysis, using analog Stage-1 metrics."""
from __future__ import annotations
import csv, gzip, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from analog_data_analysis import DATA, OUT, load_gray, metrics

DEST = OUT / 'digital_campaign'
CONDITIONS = ('digital_1Mbps_90dB','digital_2Mbps_85dB','digital_2Mbps_90dB',
              'digital_3Mbps_85dB','digital_3Mbps_90dB','digital_4Mbps_85',
              'digital_4Mbps_90dB')

def one(condition):
    root=DATA/'digital_REDS'/condition
    gtroot=DATA/'GT_320x240'
    paths=sorted(gtroot.glob('*/*.png'))
    if len(paths)!=27000: raise ValueError(len(paths))
    DEST.mkdir(parents=True,exist_ok=True)
    target=DEST/f'{condition}.csv.gz'
    temp=target.with_suffix('.gz.tmp')
    prev_scene=None;prev_gt=prev_rx=None
    with gzip.open(temp,'wt',newline='',compresslevel=3) as h:
        writer=None
        for n,gp in enumerate(paths,1):
            rel=gp.relative_to(gtroot);stem=root/rel
            bmp=stem.with_suffix('.bmp');js=stem.with_suffix('.json')
            if not bmp.is_file() or not js.is_file(): raise FileNotFoundError(stem)
            gt=load_gray(gp);rx=load_gray(bmp);meta=json.loads(js.read_text())
            scene=rel.parts[0]
            m=metrics(gt,rx,prev_gt if scene==prev_scene else None,
                      prev_rx if scene==prev_scene else None)
            diff=gt.astype(np.uint8)^rx.astype(np.uint8)
            row=dict(condition=condition,scene=scene,frame=int(gp.stem),
                     relative_path=str(rel),bit_rate=meta['bit_rate'],
                     frame_correlation=meta['frame_correlation'],
                     row_sync_failures=sum(bool(x) for x in meta['row_sync_failures']),
                     row_sync_ok_count=sum(bool(x) for x in meta['row_sync_ok']),
                     predicted_row_count=len(meta['predicted_rows']),
                     filled_rows=meta['filled_rows'],filled_pixels=meta['filled_pixels'],
                     clock_error_ppm=meta['clock_error_ppm'],
                     exact_fraction=float(np.mean(gt==rx)),
                     bit_error_fraction=float(np.unpackbits(diff).mean()),**m)
            if writer is None:
                writer=csv.DictWriter(h,fieldnames=list(row));writer.writeheader()
            writer.writerow(row)
            prev_scene,prev_gt,prev_rx=scene,gt,rx
            if n%5000==0: print(condition,n,flush=True)
    temp.replace(target)
    return condition

if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=4) as pool:
        for result in pool.map(one,CONDITIONS):print('finished',result,flush=True)
