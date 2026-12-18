"""Scene-aware summaries and publication figures for digital reception."""
from __future__ import annotations
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from digital_campaign_images import DEST,CONDITIONS
from analog_data_analysis import DATA,load_gray

RNG=np.random.default_rng(20261218)
def ci(a):
    a=np.asarray(a,dtype=float);a=a[np.isfinite(a)]
    if not len(a):return (np.nan,np.nan,np.nan)
    draws=RNG.integers(len(a),size=(2000,len(a)))
    return (float(a.mean()),*map(float,np.quantile(a[draws].mean(1),[.025,.975])))
def save(fig,name):
    p=DEST/'figures';p.mkdir(exist_ok=True)
    for ext in ('png','pdf','svg'):fig.savefig(p/f'{name}.{ext}',dpi=180,bbox_inches='tight')
    plt.close(fig)
def run():
    full=pd.concat([pd.read_csv(DEST/f'{c}.csv.gz') for c in CONDITIONS],ignore_index=True)
    if len(full)!=189000:raise ValueError(len(full))
    full['rate_mbps']=full.bit_rate.astype(int)//1000000
    full['attenuation_db']=full.condition.str.extract(r'_(85|90)(?:dB)?$').astype(int)
    full['frame_exact']=(full.exact_fraction==1).astype(int)
    full['has_row_failure']=(full.row_sync_failures>0).astype(int)
    full['has_predicted_row']=(full.predicted_row_count>0).astype(int)
    cols=['bit_error_fraction','exact_fraction','frame_exact','ssim','mae','high_frequency_rmse','row_sync_failures','has_row_failure','predicted_row_count','has_predicted_row','frame_correlation']
    scene=full.groupby(['condition','rate_mbps','attenuation_db','scene'],as_index=False)[cols].mean()
    scene.to_csv(DEST/'scene_metrics.csv',index=False)
    rows=[]
    for (condition,rate,db),part in full.groupby(['condition','rate_mbps','attenuation_db']):
        unit=scene[scene.condition==condition]
        row=dict(condition=condition,rate_mbps=rate,attenuation_db=db,frames=len(part),scenes=len(unit),
                 finite_psnr_mean=float(part.psnr.replace([np.inf,-np.inf],np.nan).mean()),
                 finite_psnr_median=float(part.psnr.replace([np.inf,-np.inf],np.nan).median()),
                 ssim_p5=float(part.ssim.quantile(.05)),
                 bit_error_fraction_p95=float(part.bit_error_fraction.quantile(.95)),
                 perfect_psnr_frames=int(np.isinf(part.psnr).sum()))
        for col in cols:
            val,lo,hi=ci(unit[col]);row[col+'_mean']=val;row[col+'_ci_lo']=lo;row[col+'_ci_hi']=hi
        rows.append(row)
    summary=pd.DataFrame(rows).sort_values(['rate_mbps','attenuation_db'])
    summary.to_csv(DEST/'condition_summary.csv',index=False)
    paired=[]
    for rate in (2,3,4):
        sub=scene[scene.rate_mbps==rate]
        for col in ('bit_error_fraction','frame_exact','ssim','has_row_failure','predicted_row_count'):
            wide=sub.pivot(index='scene',columns='attenuation_db',values=col)
            if wide.shape!=(270,2) or wide.isna().any().any():raise ValueError((rate,col))
            val,lo,hi=ci(wide[90]-wide[85]);paired.append(dict(rate_mbps=rate,metric=col,change_90_minus_85=val,ci_lo=lo,ci_hi=hi))
    pd.DataFrame(paired).to_csv(DEST/'paired_90_minus_85.csv',index=False)
    sel=pd.read_csv(DEST/'selected_metrics.csv');pat=pd.read_csv(DEST/'pattern_metrics.csv');iq=pd.read_csv(DEST/'iq_metrics.csv')
    if len(sel)!=120 or len(pat)!=60 or len(iq)!=186:raise ValueError('IQ set count')
    sel.groupby('rate_mbps').agg(captures=('psnr','size'),perfect=('mae',lambda x:int((x==0).sum())),mae_mean=('mae','mean'),ssim_mean=('ssim','mean')).to_csv(DEST/'selected_summary.csv')
    pat.groupby(['rate_mbps','pattern']).agg(captures=('psnr','size'),perfect=('mae',lambda x:int((x==0).sum())),mae_mean=('mae','mean'),ssim_mean=('ssim','mean')).to_csv(DEST/'pattern_summary.csv')
    iq.groupby(['kind','rate_mbps']).agg(windows=('source_id','size'),ddc_hz=('if_hz','median'),carrier_to_floor_db=('carrier_to_floor_db','median'),modulation_power_sample2=('modulation_power_sample2','median'),obw95_hz=('obw95_hz','median')).to_csv(DEST/'iq_summary.csv')
    spatial=pd.read_csv(DEST/'spatial_scene_metrics.csv')
    spatial.groupby('condition').agg(scenes=('scene','size'),error_sd=('error_sd','mean'),lag1_x=('lag1_x','mean'),lag1_y=('lag1_y','mean'),row_mean_error_sd=('row_mean_error_sd','mean')).to_csv(DEST/'spatial_summary.csv')
    fig,ax=plt.subplots(1,3,figsize=(12,3.5))
    for db,sub in summary.groupby('attenuation_db'):
        for a,key,label in zip(ax,('finite_psnr_mean','bit_error_fraction_mean','ssim_mean'),('Mean frame PSNR (dB)','Decoded bit difference','SSIM')):
            a.plot(sub.rate_mbps,sub[key],marker='o',label=f'{db} dB');a.set(xlabel='Bit rate (Mbps)',ylabel=label);a.grid(alpha=.25)
    ax[0].legend();save(fig,'01_full_quality')
    fig,ax=plt.subplots(1,2,figsize=(9,3.5))
    for db,sub in summary.groupby('attenuation_db'):
        ax[0].plot(sub.rate_mbps,sub.has_row_failure_mean,marker='o',label=f'{db} dB')
        ax[1].plot(sub.rate_mbps,sub.predicted_row_count_mean,marker='o',label=f'{db} dB')
    ax[0].set(xlabel='Bit rate (Mbps)',ylabel='Frames with row sync failure')
    ax[1].set(xlabel='Bit rate (Mbps)',ylabel='Mean predicted rows per frame')
    for a in ax:a.grid(alpha=.25);a.legend()
    save(fig,'02_decoder_diagnostics')
    fig,ax=plt.subplots(figsize=(6,3.5))
    for kind,g in iq.groupby('kind'):
        q=g.assign(normalized_obw95=g.obw95_hz/(g.rate_mbps*1e6)).groupby('rate_mbps').normalized_obw95.median()
        ax.plot(q.index,q.values,marker='o',label=kind)
    ax.set(xlabel='Bit rate (Mbps)',ylabel='DDC modulation OBW95 / bit rate');ax.grid(alpha=.25);ax.legend();save(fig,'03_ddc_bandwidth')
    sp=spatial.groupby('condition',as_index=False).agg(error_sd=('error_sd','mean'),lag1_x=('lag1_x','mean'),row_mean_error_sd=('row_mean_error_sd','mean'))
    fig,ax=plt.subplots(1,2,figsize=(9,3.5))
    ax[0].bar(sp.condition,sp.error_sd);ax[0].set(ylabel='Mean spatial error SD (gray levels)')
    ax[1].bar(sp.condition,sp.row_mean_error_sd);ax[1].set(ylabel='SD of row mean error')
    for a in ax:a.tick_params(axis='x',rotation=70);a.grid(axis='y',alpha=.25)
    save(fig,'04_spatial_error')
    rel='026/00000063'
    fig,axes=plt.subplots(2,4,figsize=(12,6))
    frames=[('GT',load_gray(DATA/'GT_320x240'/(rel+'.png')))]
    frames += [(c.replace('digital_',''),load_gray(DATA/'digital_REDS'/c/(rel+'.bmp'))) for c in CONDITIONS]
    for ax,(label,frame) in zip(axes.flat,frames):
        ax.imshow(frame,cmap='gray',vmin=0,vmax=255,interpolation='nearest')
        ax.set_title(label,fontsize=9);ax.axis('off')
    save(fig,'05_same_gt_frame')
    print('summarized',len(full),'full frames',len(iq),'IQ windows')
if __name__=='__main__':run()
