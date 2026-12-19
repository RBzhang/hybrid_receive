"""Read-only Stage-1 analog metrics for the added 300 kSPS / 85 dB set."""
from __future__ import annotations
import csv,gzip,json
from analog_data_analysis import DATA,OUT,load_gray,metrics,metadata

DEST=OUT/'attenuation_300ksps'
def run():
    paths=sorted((DATA/'GT_320x240').glob('*/*.png'))
    if len(paths)!=27000:raise ValueError(len(paths))
    root=DATA/'REDS_300K_85dB';DEST.mkdir(parents=True,exist_ok=True)
    target=DEST/'85db_image_metrics.csv.gz';temp=DEST/'85db_image_metrics.csv.gz.tmp'
    prev_scene=None;prev_gt=prev_rx=None
    with gzip.open(temp,'wt',newline='',compresslevel=3) as h:
        w=None
        for n,gp in enumerate(paths,1):
            rel=gp.relative_to(DATA/'GT_320x240');stem=root/rel
            bmp=stem.with_suffix('.bmp');js=stem.with_suffix('.json')
            if not bmp.is_file() or not js.is_file():raise FileNotFoundError(stem)
            m=json.loads(js.read_text())
            if (m['pixel_rate_hz']!=300000 or m['frame_width']!=320 or
                m['frame_height']!=240 or m['frame_byte_slots']!=100000 or
                m['scan_order']!='serpentine'):raise ValueError(js)
            gt=load_gray(gp);rx=load_gray(bmp);scene=rel.parts[0]
            row=dict(attenuation_db=85,scene=scene,frame=int(gp.stem),relative_path=rel.as_posix())
            row.update(metrics(gt,rx,prev_gt if prev_scene==scene else None,
                               prev_rx if prev_scene==scene else None))
            row.update(metadata(m))
            if w is None:w=csv.DictWriter(h,fieldnames=list(row));w.writeheader()
            w.writerow(row)
            prev_scene,prev_gt,prev_rx=scene,gt,rx
            if n%5000==0:print('85 dB',n,flush=True)
    temp.replace(target)
    print('wrote',target)
if __name__=='__main__':run()
