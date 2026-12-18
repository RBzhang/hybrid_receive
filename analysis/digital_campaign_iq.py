"""Digital selected images and IQ: GT pairing and per-rate time-domain DDC."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
import numpy as np
from analog_data_analysis import DATA,OUT,load_gray,metrics
from iq_spectrum import SELECTED,PATTERNS
from attenuation_300_iq import selected_gt_match
from pattern_analysis import analyze

DEST=OUT/'digital_campaign';NFFT=32768
FRAME_BITS=127+240*(31+320*8)

def write(path,rows):
    with path.open('w',newline='') as h:
        keys=list(dict.fromkeys(k for row in rows for k in row))
        w=csv.DictWriter(h,fieldnames=keys);w.writeheader();w.writerows(rows)

def one_psd(x,fs,centers,if_hz):
    win=np.hanning(NFFT);scale=fs*np.sum(win**2)
    osc=np.exp(-2j*np.pi*if_hz*np.arange(NFFT)/fs)
    p=np.zeros(NFFT)
    for c in centers:
        start=int(c)-NFFT//2
        z=np.asarray(x[start:start+NFFT],dtype=np.complex128)*osc
        p+=abs(np.fft.fft(z*win))**2
    return np.fft.fftshift(p/(len(centers)*scale))

def run():
    DEST.mkdir(parents=True,exist_ok=True)
    refs=[load_gray(DATA/'GT_320x240'/p) for p in SELECTED]
    pats=[load_gray(DATA/'test_patterns_320x240'/p) for p in PATTERNS]
    selected=[];patterns=[];iq=[];unpaired=[]
    psddir=DEST/'psd_npz';psddir.mkdir(exist_ok=True)
    for kind,folder in (('selected',DATA/'digital_IQ_select'),('test',DATA/'digital_IQ_test')):
        for run in sorted(folder.iterdir()):
            if not run.is_dir():continue
            for info in sorted(run.glob('*.json')):
                stem=info.with_suffix('');num=int(stem.name.rsplit('_',1)[-1]);bmp=stem.with_suffix('.bmp');raw=stem.with_suffix('.fc32')
                if not bmp.is_file() or not raw.is_file():raise FileNotFoundError(stem)
                m=json.loads(info.read_text());cap=m['iq_capture'];rate=int(m['bit_rate']);fs=float(cap['sample_rate_hz']);center=cap['estimated_header_offset_in_file']
                expected=cap['sample_index_end_exclusive']-cap['sample_index_start']
                if not cap['window_complete'] or raw.stat().st_size!=expected*8 or m['width']!=320 or m['height']!=240:raise ValueError(stem)
                rx=load_gray(bmp);source=run.name+'/'+stem.name
                if kind=='selected' and 1<=num<=10:
                    best,corr,second=selected_gt_match(rx,refs)
                    if best==num and corr>0.5:
                        selected.append(dict(rate_mbps=rate//1000000,repeat=int(run.name[-1]),number=num,source_id=source,gt_relative_path=SELECTED[num-1],match_corr=corr,**metrics(refs[num-1],rx)))
                    else:unpaired.append(dict(source_id=source,reason='ambiguous_selected_gt',best_gt=best,correlation=corr))
                elif kind=='test' and 1<=num<=5:
                    patterns.append(dict(rate_mbps=rate//1000000,repeat=int(run.name[-1]),number=num,source_id=source,pattern=PATTERNS[num-1],**metrics(pats[num-1],rx),**analyze(pats[num-1],rx,num)))
                else:unpaired.append(dict(source_id=source,reason='extra_index'))
                x=np.memmap(raw,dtype='<c8',mode='r')
                if not np.isfinite(x).all():raise ValueError('nonfinite '+str(raw))
                if_hz=rate/20
                frame_end=center+int(round(FRAME_BITS*fs/rate))
                centers=np.linspace(center+NFFT,frame_end-NFFT,64).astype(int)
                if centers[0]-NFFT//2<0 or centers[-1]+NFFT//2>len(x):raise ValueError('window bounds '+str(raw))
                f=np.fft.fftshift(np.fft.fftfreq(NFFT,1/fs))
                p=one_psd(x,fs,centers,if_hz)
                outer=abs(f)>1.5*rate
                floor=float(np.median(p[outer]))
                band=(abs(f)<1.5*rate)&(abs(f)>max(3000,3*fs/NFFT))
                q=np.where(band,np.maximum(p-5*floor,0),0)
                total=q.sum()*fs/NFFT
                def width(frac):
                    if total<=0:return math.nan
                    c=np.cumsum(q)/q.sum()
                    return float(np.interp((1+frac)/2,c,f)-np.interp((1-frac)/2,c,f))
                centerbin=int(np.argmin(abs(f)))
                iq.append(dict(kind=kind,rate_mbps=rate//1000000,repeat=int(run.name[-1]),number=num,source_id=source,
                               sample_rate_hz=fs,if_hz=if_hz,iq_samples=len(x),carrier_to_floor_db=10*np.log10(max(p[centerbin],1e-300)/max(floor,1e-300)),
                               modulation_power_sample2=total,obw90_hz=width(.9),obw95_hz=width(.95),obw99_hz=width(.99),
                               frame_correlation=m['frame_correlation'],
                               row_sync_failures=sum(bool(v) for v in m['row_sync_failures']),
                               predicted_row_count=len(m['predicted_rows']),
                               filled_rows=m['filled_rows'],filled_pixels=m['filled_pixels']))
                np.savez_compressed(psddir/(source.replace('/','_')+'.npz'),frequency_hz=f,ddc_psd_sample2_hz=p,ddc_frequency_hz=if_hz)
            print('IQ',run.name,flush=True)
    write(DEST/'selected_metrics.csv',selected);write(DEST/'pattern_metrics.csv',patterns);write(DEST/'iq_metrics.csv',iq);write(DEST/'unpaired.csv',unpaired)
    print('counts',len(selected),len(patterns),len(iq),len(unpaired))

if __name__=='__main__':run()
