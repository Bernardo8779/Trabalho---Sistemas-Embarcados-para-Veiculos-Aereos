"""FFT dos dados de bancada (pip install numpy matplotlib)."""
import argparse,csv
import numpy as np
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--out',default='vibration.png');a=p.parse_args()
with open(a.csv,newline='') as f: rows=list(csv.DictReader(f))
if len(rows)<32: raise SystemExit('Amostras insuficientes')
t=np.array([int(r['timestamp_us']) for r in rows],dtype=np.int64)
dt=np.diff(t)%(2**32); median=np.median(dt)
if median<=0 or np.any(dt>1.5*median): raise SystemExit('Lacunas detectadas; capture novamente para FFT.')
t=np.r_[0,np.cumsum(dt)]/1e6; u=np.linspace(0,t[-1],len(t)); fs=1/(u[1]-u[0]); win=np.hanning(len(u));freq=np.fft.rfftfreq(len(u),1/fs)
for axis in ('ax','ay','az'):
    x=np.interp(u,t,[int(r[axis]) for r in rows]); amp=2*np.abs(np.fft.rfft((x-x.mean())*win))/win.sum();plt.plot(freq[1:],amp[1:],label=axis)
plt.xlabel('Frequencia (Hz)');plt.ylabel('Amplitude (contagens ADC do IMU)');plt.legend();plt.tight_layout();plt.savefig(a.out,dpi=150)
