"""Original procedural cues for Meridian. No external samples or third party dependencies."""
from pathlib import Path
import math, wave, random, array
ROOT = Path(__file__).resolve().parents[1] / "sounds"
ROOT.mkdir(exist_ok=True)
RATE=44100
TAU=math.tau
def render(title,duration,events):
    rng=random.Random(137)
    samples=[0.] * int(RATE*duration)
    for start,length,frequency,end,gain,decay,noise in events:
        idx=int(start*RATE)
        prev=0
        for j in range(min(int(length*RATE),len(samples)-idx)):
            t=j/RATE
            x=t/length
            env=min(1.,t/.003)*math.exp(-x*decay)*min(1.,(length-t)*45)
            phase=TAU*t*(frequency+.5*x*(end-frequency))
            tone=math.sin(phase)
            white=rng.uniform(-1,1)
            prev+=min(1.,frequency/7000)*(white-prev)
            samples[idx+j]+=env*gain*((1-noise)*tone+noise*prev)
    peak=max(abs(i) for i in samples)
    pcm=array.array('h',(round(i*20000/peak) for i in samples))
    with wave.open(str(ROOT/(title+'.wav')),'wb') as out:
        out.setparams((1,2,RATE,len(pcm),'NONE','not compressed'))
        out.writeframes(pcm.tobytes())
    print(title,len(pcm),max(abs(v) for v in pcm))
def bell(at,hz,gain):
    return [(at,1.35,hz*k,hz*k*.998,gain*amp,5+k,.03) for k,amp in [(1,1),(2.003,.24),(3.92,.1)]]
def hit(t,hz,vol):
    return [(t,.21,hz*1.6,hz,vol,6,.24),(t,.12,4500,2800,vol*.5,9,.95)]
gate=[(.32,1.6,92,68,.22,.55,.18),(.3,1.6,1900,900,.6,.4,1)]
for n in range(21):
    gate+=hit(.31+.065*n+.0007*n*n,332+n*6,.22)
gate+=hit(1.95,61,1)+hit(2.04,169,.54)+[(1.94,.76,770,754,.14,6,.18)]
render("Shutter",2.8,gate)
render("Lift",2.6,bell(.04,523,.5)+bell(.48,392,.43)+bell(.91,370,.3))
render("Pulse",1.4,[(.025,.55,630,58,.65,2,.08),(.01,.3,3200,2100,.9,4,1),(.12,1.2,68,40,.44,3,.05)])
render("Radar",1.1,bell(0,830,.34)+bell(.22,622,.24))
render("Tile",.35,hit(.02,161,.62)+hit(.083,174,.37))
render("Steel",.48,hit(.02,104,.68)+[(.023,.44,1042,1037,.12,6,.14),(.034,.32,618,610,.08,4,.09)])
render("Shift",6, bell(.03,523,.45)+bell(.44,392,.4)+bell(.92,370,.36)+[(1.25+t,l,a,b,g,d,n) for t,l,a,b,g,d,n in gate]+[(2.8,3.2,72,48,.15,1,.08),(3.,3.,79,54,.11,1,.08)]+bell(4.,830,.13)+bell(4.22,622,.11))
