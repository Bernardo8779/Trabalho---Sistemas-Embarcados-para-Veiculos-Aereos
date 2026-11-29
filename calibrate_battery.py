"""Calcula coeficientes de dois pontos medidos com multimetro (tensoes em V)."""
import argparse
p=argparse.ArgumentParser();p.add_argument('adc1',type=float);p.add_argument('v1',type=float);p.add_argument('adc2',type=float);p.add_argument('v2',type=float);a=p.parse_args()
if not (0<a.adc1<a.adc2<1023 and 0<a.v1<a.v2<=14): p.error('Pontos invalidos; use ADC crescente, nao saturado, e tensoes crescentes.')
g=100*(a.v2-a.v1)/(a.adc2-a.adc1);o=100*a.v1-g*a.adc1
if g*1023+o>65535: p.error('Coeficientes fora da faixa.')
print(f'const float DIAG_GAIN = {g:.8f}f, DIAG_OFFSET = {o:.8f}f;')
