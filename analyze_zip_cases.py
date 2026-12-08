"""Run from project root: python analyze_zip_cases.py
Requires numpy and matplotlib. Inputs: outputs/zip/{CP,CI,CZ,MIX}/*.csv.
Energy uses each minute's sample over the following 60 seconds.
"""
import argparse, csv, cmath, re
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def number(s):
    s=s.strip()
    if s.endswith('d'):
        m=re.fullmatch(r'([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)([+-](?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)d',s)
        if not m: raise ValueError(s)
        return cmath.rect(float(m[1]), np.deg2rad(float(m[2])))
    return complex(s)

def read(path):
    lines=path.read_text().splitlines()
    header=next(x for x in lines if x.startswith('# timestamp,'))[2:].split(',')
    rows=list(csv.reader(x for x in lines if x and not x.startswith('#')))
    times=[datetime.strptime(r[0],'%Y-%m-%d %H:%M:%S PDT') for r in rows]
    expected=[datetime(2025,9,1)+timedelta(minutes=i) for i in range(1440)]
    if times!=expected: raise ValueError(f'{path}: timestamps missing, duplicated, or outside assigned day')
    data=np.array([[number(v) for v in r[1:]] for r in rows])
    if not np.isfinite(data).all(): raise ValueError(f'{path}: invalid numeric data')
    return {k:data[:,i] for i,k in enumerate(header[1:])}

def savecsv(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=Path('outputs/zip'));ap.add_argument('--output',type=Path,default=Path('results/zip_comparison'));a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    summary=[];houses=[];curves={};draws={};hour=np.arange(1440)/60
    for case in ['CP','CI','CZ','MIX']:
        folder=a.input/case;t=read(folder/'transformer_results.csv');meters=[read(folder/f'house{i}_meter_results.csv') for i in range(1,4)];wh=[read(folder/f'house{i}_waterheater_results.csv') for i in range(1,4)]
        for i,w in enumerate(wh):
            if case=='CP': draws[i]=w['water_demand']
            elif not np.array_equal(draws[i],w['water_demand']): raise ValueError('Water draws differ across cases')
        sin=t['power_in'];p=sin.real/1000;s=np.abs(sin)/1000
        service=sum(m['measured_real_power'].real for m in meters)/1000
        voltage=np.array([abs(m['voltage_12']) for m in meters]);loss=p-service
        row=dict(case=case,peak_transformer_input_kVA=s.max(),peak_time=str(datetime(2025,9,1)+timedelta(minutes=int(s.argmax()))),min_service_LL_V=voltage.min(),max_service_LL_V=voltage.max(),min_service_pu=voltage.min()/240,transformer_input_kWh=p.sum()/60,services_kWh=service.sum()/60,boundary_loss_kWh=loss.sum()/60,min_boundary_loss_W=loss.min()*1000,max_boundary_loss_W=loss.max()*1000)
        summary.append(row);curves[case]=(s,voltage.min(axis=0),p)
        for i,(m,w) in enumerate(zip(meters,wh),1):
            houses.append(dict(case=case,house=i,peak_service_kW=m['measured_real_power'].real.max()/1000,service_kWh=m['measured_real_power'].real.sum()/60000,min_temperature_F=w['temperature'].real.min(),max_temperature_F=w['temperature'].real.max()))
        fig,ax=plt.subplots(figsize=(10,4));ax.plot(hour,p,label='Transformer input');ax.plot(hour,service,'--',label='Sum of three services');ax.set(xlabel='Hour of September 1, 2025 (PDT)',ylabel='Real power (kW)',title=f'{case}: transformer-to-service power balance',xlim=(0,24));ax.grid(alpha=.2);ax.legend();fig.tight_layout();fig.savefig(a.output/f'power_balance_{case}.png',dpi=180);plt.close(fig)
    savecsv(a.output/'zip_comparison.csv',summary);savecsv(a.output/'house_summary.csv',houses)
    fig,axes=plt.subplots(2,1,figsize=(11,7),sharex=True)
    for case,(s,v,p) in curves.items():
        axes[0].plot(hour,s,label=case,alpha=.8,linewidth=1)
        axes[1].plot(hour,v,label=case,alpha=.8,linewidth=1)
    axes[0].set(ylabel='Transformer input (kVA)',title='Four ZIP cases — original 400 kVA transformer')
    axes[1].set(ylabel='Lowest service L–L voltage (V)',xlabel='Hour of September 1, 2025 (PDT)',xlim=(0,24))
    for ax in axes:ax.grid(alpha=.2);ax.legend(ncol=4)
    fig.tight_layout();fig.savefig(a.output/'zip_timeseries.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,4))
    for ax,key,label in zip(axes,['peak_transformer_input_kVA','min_service_LL_V','transformer_input_kWh'],['Peak input (kVA)','Minimum service L–L (V)','Input energy (kWh)']):
        vals=[r[key] for r in summary];ax.bar([r['case'] for r in summary],vals,color=['#236aab','#df8c25','#38956a','#9467bd']);ax.set_title(label);ax.set_ylim(0,max(vals)*1.2)
        for j,v in enumerate(vals):ax.text(j,v,f'{v:.4f}',ha='center',va='bottom',fontsize=9)
    fig.suptitle('ZIP comparison — small differences at near-nominal voltage');fig.tight_layout();fig.savefig(a.output/'zip_summary.png',dpi=180);plt.close(fig)
    for row in summary:print(row)
    print('Validated all 28 files: 1,440 aligned finite samples each; water draws identical across cases.')
if __name__=='__main__':main()
