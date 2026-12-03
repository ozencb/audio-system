# Finds each beep in the mic recording: latency = heard onset - afplay launch; length = time above half peak.
import array, math, sys

prefix = sys.argv[1]
meta = [l.split() for l in open(prefix + ".txt")]
rate = float(next(v for k, v in meta if k == "rate"))
first = float(next(v for k, v in meta if k == "first"))
sent = [float(v) for k, v in meta if k == "sent"]
a = array.array("f"); a.frombytes(open(prefix + ".f32", "rb").read())

win = int(rate * 0.002)  # 2 ms RMS windows
env = [math.sqrt(sum(x * x for x in a[i:i + win]) / win) for i in range(0, len(a) - win, win)]
t_of = lambda i: first + i * win / rate
noise = sorted(env)[len(env) // 2]
print(f"noise floor {20*math.log10(noise+1e-9):.1f} dBFS, {len(sent)} beeps")
for n, s in enumerate(sent):
    lo = int((s - first) * rate / win)
    hi = min(len(env), lo + int(3.0 * rate / win))  # look up to 3 s after launch
    seg = env[lo:hi]
    if not seg: print(f"beep {n+1}: outside recording"); continue
    peak = max(seg)
    if peak < noise * 3:
        print(f"beep {n+1}: NOT HEARD (peak {20*math.log10(peak+1e-9):.1f} dBFS)"); continue
    on = next(i for i, v in enumerate(seg) if v > max(noise * 2.5, peak * 0.3))
    above = [i for i, v in enumerate(seg) if v > peak * 0.5]
    dur = (above[-1] - above[0] + 1) * win / rate
    print(f"beep {n+1}: latency {(t_of(lo + on) - s)*1000:6.0f} ms   heard length {dur*1000:4.0f} ms (sent 300)   "
          f"level {20*math.log10(peak):.1f} dBFS")
