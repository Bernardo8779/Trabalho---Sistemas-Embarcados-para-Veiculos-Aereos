"""Recebe pacotes do Arduino e grava CSV. Python 3; pip install pyserial."""
import argparse, csv, struct, time
from functools import reduce
from operator import xor
from pathlib import Path

FIELDS = {
    1: ['adc','voltage_cv','filtered_cv','battery_flags','work_min_us','work_max_us','work_mean_us','deadline_misses','jitter_max_us','roll_ddeg','pitch_ddeg','queue_drops'],
    2: ['ax','ay','az','time_low','time_high','sample_misses','queue_drops','reserved1','reserved2','reserved3','reserved4','reserved5'],
    3: ['rms_x','rms_y','rms_z','pp_x','pp_y','pp_z','adc','voltage_cv','filtered_cv','battery_state','sample_misses','queue_drops'],
}

def decode(buffer):
    """Consome bytearray; retorna pacotes completos; ressincroniza em caso de erro."""
    while len(buffer) >= 2:
        if buffer[:2] != b'\xa5\x5a':
            del buffer[0]; continue
        if len(buffer)<30: return
        p=buffer[:30]
        if p[2] not in FIELDS or reduce(xor,p[2:29],0)!=p[29]:
            del buffer[0]; continue
        del buffer[:30]
        seq,*values=struct.unpack('<H12h',p[3:29]); kind=p[2]
        row=dict(zip(FIELDS[kind],values))
        for key in ('queue_drops','sample_misses','pp_x','pp_y','pp_z'):
            if key in row: row[key] &= 65535
        if kind==2:
            row['timestamp_us']=(row.pop('time_high')&65535)<<16 | (row.pop('time_low')&65535)
        yield kind,seq,row

def main():
    import serial
    p=argparse.ArgumentParser();p.add_argument('port');p.add_argument('--seconds',type=float,default=30);p.add_argument('--out',default='logs');a=p.parse_args()
    dest=Path(a.out);dest.mkdir(parents=True,exist_ok=True)
    files={};writers={};buffer=bytearray();last=None;gaps=0
    try:
        with serial.Serial(a.port,115200,timeout=.1) as ser:
            end=time.monotonic()+a.seconds
            while time.monotonic()<end:
                buffer.extend(ser.read(ser.in_waiting or 1))
                for kind,seq,row in decode(buffer):
                    if last is not None: gaps+=(seq-last-1)&65535
                    last=seq;row={'seq':seq,**row}
                    if kind not in writers:
                        f=(dest/f'type_{kind}.csv').open('w',newline='');files[kind]=f
                        writers[kind]=csv.DictWriter(f,fieldnames=list(row));writers[kind].writeheader()
                    writers[kind].writerow(row)
    finally:
        for f in files.values(): f.close()
    print(f'Pacotes ausentes entre sequencias recebidas: {gaps}; arquivos em {dest}')
if __name__=='__main__': main()
