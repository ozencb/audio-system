import wave,array,math,sys
def load(fn):
    w=wave.open(fn); sr=w.getframerate(); a=array.array('h',w.readframes(w.getnframes())); return sr,a
for fn in sys.argv[1:]:
    sr,a=load(fn)
    # 3 kHz band energy via simple bandpass (biquad), then 0.5 ms envelope
    f0,Q=3000,4; w0=2*math.pi*f0/sr; al=math.sin(w0)/(2*Q); b0,b2=al,-al; a0,a1,a2=1+al,-2*math.cos(w0),1-al
    x1=x2=y1=y2=0.0; y=[]
    for x in a:
        v=(b0*x+b2*x2-a1*y1-a2*y2)/a0; x2,x1=x1,x; y2,y1=y1,v; y.append(abs(v))
    W=int(sr*0.0005); env=[sum(y[i:i+W])/W for i in range(0,len(y)-W,W)]
    noise=sorted(env)[len(env)//2]; dt=W/sr
    # events: envelope above 10x noise, grouped within 600 ms
    ev=[]; i=0
    while i<len(env):
        if env[i]>noise*10:
            ev.append(i); i+=int(0.6/dt)
        else: i+=1
    print(f"{fn}: noise {noise:.0f}, {len(ev)} click events")
    deltas=[]
    for e in ev:
        seg=env[max(0,e-int(0.05/dt)):e+int(0.5/dt)]; base=max(0,e-int(0.05/dt))
        # local peaks: max in +-4 ms, above 8x noise
        pk=[(j,v) for j,v in enumerate(seg) if v>noise*8 and v==max(seg[max(0,j-8):j+9])]
        pk.sort(key=lambda p:-p[1]); top=sorted(pk[:2])
        desc=", ".join(f"{(base+j)*dt*1000:.1f}ms:{v/noise:.0f}x" for j,v in top)
        if len(top)==2: deltas.append(((top[1][0]-top[0][0])*dt*1000, top[0][1]/top[1][1]))
        print("   ", desc)
    if deltas: print("   gap between the two arrivals (ms):", [round(d,1) for d,_ in deltas])
