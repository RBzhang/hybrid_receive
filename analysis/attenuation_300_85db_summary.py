"""Scene-paired 85 dB comparison to the existing 80/90 dB captures."""
from __future__ import annotations
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analog_data_analysis import DATA,OUT,load_gray
from attenuation_300_spatial import correlation

DEST=OUT/'attenuation_300ksps';RNG=np.random.default_rng(20261219)
METRICS=('psnr','ssim','mae','low_frequency_rmse','high_frequency_rmse','temporal_difference_error')
def ci(v):
    a=np.asarray(v,dtype=float);a=a[np.isfinite(a)]
    d=RNG.integers(len(a),size=(3000,len(a)))
    return float(a.mean()),*map(float,np.quantile(a[d].mean(1),[.025,.975]))
def save(fig,name):
    p=DEST/'figures';p.mkdir(exist_ok=True)
    for ext in ('png','pdf','svg'):fig.savefig(p/f'{name}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)
def run():
    cols=['attenuation_db','scene','frame','relative_path',*METRICS,'pilot_corr_min','frequency_fit_residual_radians']
    current=pd.read_csv(DEST/'85db_image_metrics.csv.gz',usecols=cols)
    old=pd.read_csv(DEST/'image_metrics.csv.gz',usecols=cols)
    old=old[old.attenuation_db.isin((80,90))]
    allframes=pd.concat([old,current],ignore_index=True)
    if len(allframes)!=81000 or allframes.groupby('attenuation_db').size().to_dict()!={80:27000,85:27000,90:27000}:raise ValueError('counts')
    keys=[set(x.relative_path) for _,x in allframes.groupby('attenuation_db')]
    if keys[0]!=keys[1] or keys[1]!=keys[2] or len(keys[0])!=27000:raise ValueError('GT mismatch')
    scenes=allframes.groupby(['attenuation_db','scene'],as_index=False)[list(METRICS)].mean()
    rows=[]
    for db,part in allframes.groupby('attenuation_db'):
        scene=scenes[scenes.attenuation_db==db]
        row=dict(attenuation_db=db,frames=len(part),scenes=len(scene),
                 psnr_median=float(part.psnr.median()),psnr_p5=float(part.psnr.quantile(.05)),
                 pilot_corr_min_median=float(part.pilot_corr_min.median()),
                 frequency_fit_residual_median_rad=float(part.frequency_fit_residual_radians.median()))
        for key in METRICS:
            val,lo,hi=ci(scene[key]);row[key+'_mean']=val;row[key+'_ci_lo']=lo;row[key+'_ci_hi']=hi
        rows.append(row)
    summary=pd.DataFrame(rows);summary.to_csv(DEST/'85db_condition_comparison.csv',index=False)
    changes=[]
    for metric in METRICS:
        wide=scenes.pivot(index='scene',columns='attenuation_db',values=metric)
        if wide.shape!=(270,3) or wide.isna().any().any():raise ValueError('scene mismatch')
        for a,b in ((80,85),(85,90)):
            val,lo,hi=ci(wide[b]-wide[a]);changes.append(dict(metric=metric,from_db=a,to_db=b,mean_change=val,ci_lo=lo,ci_hi=hi))
    pd.DataFrame(changes).to_csv(DEST/'85db_paired_scene_changes.csv',index=False)
    fig,ax=plt.subplots(1,2,figsize=(9,3.5))
    for a,key,label in zip(ax,('psnr','ssim'),('Mean frame PSNR (dB)','Mean frame SSIM')):
        a.errorbar(summary.attenuation_db,summary[key+'_mean'],
                   yerr=[summary[key+'_mean']-summary[key+'_ci_lo'],summary[key+'_ci_hi']-summary[key+'_mean']],marker='o',capsize=3)
        a.set(xlabel='Attenuation (dB)',ylabel=label);a.grid(alpha=.25)
    save(fig,'13_85db_quality')
    rel='026/00000063';gt=load_gray(DATA/'GT_320x240'/(rel+'.png'))
    fig,ax=plt.subplots(1,4,figsize=(11,3));images=[('GT',gt)]
    for db in (80,85,90):
        root=DATA/'REDS_300K_85dB' if db==85 else DATA/'newsample'/f'300KSPS_{db}dB'
        images.append((f'{db} dB',load_gray(root/(rel+'.bmp'))))
    for a,(label,im) in zip(ax,images):a.imshow(im,cmap='gray',vmin=0,vmax=255,interpolation='nearest');a.set_title(label);a.axis('off')
    save(fig,'14_85db_example')
    spatial=[];count=np.zeros(16,dtype=np.int64);s=np.zeros(16);s2=np.zeros(16)
    for gp in sorted((DATA/'GT_320x240').glob('*/00000000.png')):
        rel=gp.relative_to(DATA/'GT_320x240');gt=load_gray(gp);rx=load_gray(DATA/'REDS_300K_85dB'/rel.with_suffix('.bmp'));e=(rx-gt).astype(float);bins=np.minimum(gt.astype(int)//16,15)
        spatial.append(dict(scene=rel.parts[0],error_sd=e.std(),lag1_x=correlation(e[:,:-1],e[:,1:]),lag1_y=correlation(e[:-1],e[1:]),row_mean_error_sd=e.mean(1).std()))
        count+=np.bincount(bins.ravel(),minlength=16);s+=np.bincount(bins.ravel(),weights=e.ravel(),minlength=16);s2+=np.bincount(bins.ravel(),weights=(e*e).ravel(),minlength=16)
    pd.DataFrame(spatial).to_csv(DEST/'85db_spatial_scene_metrics.csv',index=False)
    pd.DataFrame([dict(gray_lo=i*16,gray_hi=min(255,i*16+15),pixels=count[i],mean_error=s[i]/count[i],error_sd=np.sqrt(max(0,s2[i]/count[i]-(s[i]/count[i])**2))) for i in range(16)]).to_csv(DEST/'85db_conditional_gray_error.csv',index=False)
    print('summarized 85 dB and paired 80/90 dB')
if __name__=='__main__':run()
