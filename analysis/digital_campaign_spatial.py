"""Spatial and gray-conditioned digital image residuals; one frame per scene."""
from __future__ import annotations
import numpy as np,pandas as pd
from analog_data_analysis import DATA,load_gray
from attenuation_300_spatial import correlation
from digital_campaign_images import DEST,CONDITIONS

def run():
    paths=sorted((DATA/'GT_320x240').glob('*/00000000.png'))
    if len(paths)!=270:raise ValueError(len(paths))
    rows=[];gray=[]
    for c in CONDITIONS:
        counts=np.zeros(16,dtype=np.int64);s=np.zeros(16);s2=np.zeros(16)
        for gp in paths:
            rel=gp.relative_to(DATA/'GT_320x240')
            gt=load_gray(gp);rx=load_gray(DATA/'digital_REDS'/c/rel.with_suffix('.bmp'))
            e=(rx-gt).astype(float);b=np.minimum(gt.astype(int)//16,15)
            rows.append(dict(condition=c,scene=rel.parts[0],error_sd=e.std(),
                             lag1_x=correlation(e[:,:-1],e[:,1:]),
                             lag1_y=correlation(e[:-1],e[1:]),
                             row_mean_error_sd=e.mean(1).std(),column_mean_error_sd=e.mean(0).std()))
            counts+=np.bincount(b.ravel(),minlength=16)
            s+=np.bincount(b.ravel(),weights=e.ravel(),minlength=16)
            s2+=np.bincount(b.ravel(),weights=(e*e).ravel(),minlength=16)
        for k,n in enumerate(counts):
            mu=s[k]/n if n else np.nan
            gray.append(dict(condition=c,gray_lo=k*16,gray_hi=min(255,k*16+15),pixels=n,
                             mean_error=mu,error_sd=np.sqrt(max(0,s2[k]/n-mu*mu)) if n else np.nan))
        print('spatial',c,flush=True)
    DEST.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(rows).to_csv(DEST/'spatial_scene_metrics.csv',index=False)
    pd.DataFrame(gray).to_csv(DEST/'conditional_gray_error.csv',index=False)
if __name__=='__main__':run()
