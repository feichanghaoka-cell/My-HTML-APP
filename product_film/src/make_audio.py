"""Original synthesized soundtrack + SFX, synced to timings.json.  Usage: make_audio.py <timings.json> <out.wav>"""
import sys, json, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
T = json.load(open(sys.argv[1])); SR = 48000; FPS = T["fps"]; DUR = T["shots"]["end"] / FPS
N = int(SR * DUR); t = np.arange(N) / SR; rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)
def filt(x, lo=None, hi=None, order=2):
    if lo and hi: sos = butter(order, [lo, hi], "bandpass", fs=SR, output="sos")
    elif lo: sos = butter(order, lo, "highpass", fs=SR, output="sos")
    else: sos = butter(order, hi, "lowpass", fs=SR, output="sos")
    return sosfilt(sos, x)
def env(n, a, d): # attack/decay seconds
    x = np.arange(n) / SR; return np.minimum(x / max(a, 1e-4), 1) * np.exp(-np.maximum(x - a, 0) / d)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[: N - i]; l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    L[i:i + len(sig)] += sig * l * gain; R[i:i + len(sig)] += sig * r * gain
def sm(x, a, b): return np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
sh = {k: v / FPS for k, v in T["shots"].items()}

# ---- drone pad (D minor -> D major lift for the hero)
def pad(freqs, amp_env, detune=0.004, bright=900):
    out_l = np.zeros(N); out_r = np.zeros(N)
    for f in freqs:
        for k, d in enumerate((-detune, 0, detune)):
            ph = rng.uniform(0, 6.28); x = np.zeros(N)
            for h in range(1, 7): x += np.sin(2 * np.pi * f * (1 + d) * h * t + ph * h) / h ** 1.6
            x *= 1 + 0.25 * np.sin(2 * np.pi * (0.07 + 0.03 * k) * t + ph)
            (out_l if k != 2 else out_r)[:] += x; (out_r if k == 1 else out_l)[:] += 0 * x
            if k == 0: out_r += 0.4 * x
            if k == 2: out_l += 0.4 * x
    return filt(out_l, hi=bright) * amp_env, filt(out_r, hi=bright) * amp_env
D = 36.71
e1 = sm(t, 0, 2.5) * (1 - 0.35 * sm(t, sh["wire"], sh["explode"])) * (1 - sm(t, sh["hero"] - 0.3, sh["hero"] + 0.6)) 
a, b = pad([D * 2, D * 3, D * 4, D * 4 * 1.189], e1 * 0.024); L += a; R += b
e2 = sm(t, sh["hero"] - 0.4, sh["hero"] + 0.5) * (1 - sm(t, DUR - 1.6, DUR - 0.05))
a, b = pad([D * 2, D * 3, D * 4, D * 5, D * 6, D * 8], e2 * 0.026, bright=1500); L += a; R += b
# sub bass
sub = np.sin(2 * np.pi * D * t) * 0.07 * sm(t, 0.3, 2.5) * (1 - sm(t, DUR - 1.8, DUR - 0.1)); L += sub; R += sub

# ---- minimal pulse (100 BPM): soft kick + tick, muted during the scan and the assembly
beat = 0.6
def kick(g=1.0):
    n = int(0.35 * SR); x = np.arange(n) / SR
    return np.sin(2 * np.pi * (42 * x + 60 * (1 - np.exp(-x * 30)) / 30)) * np.exp(-x / 0.11) * g
def tick(g=1.0):
    n = int(0.05 * SR); return filt(rng.standard_normal(n), lo=6000) * env(n, 0.0005, 0.008) * g
k = 0
while k * beat < DUR - 2.2:
    tt = k * beat
    lvl = sm(tt, 2.4, 3.2) * (1 - sm(tt, sh["wire"] + 0.2, sh["wire"] + 0.8) * (1 - sm(tt, sh["explode"] - 0.1, sh["explode"]))) * (1 - 0.75 * sm(tt, sh["assemble"] - 0.2, sh["assemble"]) * (1 - sm(tt, sh["hero"] - 0.1, sh["hero"])))
    if lvl > 0.02:
        add(kick(), tt, 0, 0.30 * lvl)
        add(tick(), tt + beat / 2, 0.3, 0.05 * lvl); add(tick(0.6), tt + beat * 0.75, -0.3, 0.04 * lvl)
    k += 1

# ---- whoosh / riser
def whoosh(d, f0, f1, g=1.0, rise=0.5):
    n = int(d * SR); x = np.linspace(0, 1, n); nz = rng.standard_normal(n); out = np.zeros(n); B = 2048
    win = np.hanning(B)
    for i in range(0, n - B, B // 2):
        fc = f0 * (f1 / f0) ** x[i]; out[i:i + B] += filt(nz[i:i + B], lo=fc * 0.7, hi=min(fc * 1.5, 20000)) * win
    e = np.where(x < rise, sm(x, 0, rise), 1 - sm(x, rise, 1)); return out * e * g
def impact(g=1.0):
    n = int(2.2 * SR); x = np.arange(n) / SR
    body = np.sin(2 * np.pi * (34 * x + 50 * (1 - np.exp(-x * 14)) / 14)) * np.exp(-x / 0.55)
    return (body + 0.35 * filt(rng.standard_normal(n), hi=260) * np.exp(-x / 0.25)) * g
for a0, a1 in T["light_sweeps"]:
    d = (a1 - a0) / FPS; s = whoosh(d, 500, 2600, 0.05); i = int(a0 / FPS * SR); pan = np.linspace(-0.8, 0.8, len(s))
    add(s * np.cos((pan + 1) * np.pi / 4) * 1.4, a0 / FPS, -1); add(s * np.sin((pan + 1) * np.pi / 4) * 1.4, a0 / FPS, 1)
add(impact(), 0.72, 0, 0.5)
for c in (sh["macro"], sh["macro_b"], sh["wire"]): add(whoosh(0.5, 300, 1500, 0.09, 0.6), c - 0.3, 0)
# scan up: rising tone + shimmer;  scan down: falling
def scan(d, f0, f1, g):
    n = int(d * SR); x = np.linspace(0, 1, n); f = f0 * (f1 / f0) ** x; ph = 2 * np.pi * np.cumsum(f) / SR
    s = (np.sin(ph) + 0.5 * np.sin(2.01 * ph) + 0.3 * np.sin(3.02 * ph)) * (0.6 + 0.4 * np.sin(2 * np.pi * 17 * x * d))
    return s * np.sin(np.pi * x) ** 0.7 * g
u0, u1 = [v / FPS for v in T["sweep"]["up"]]; d0, d1 = [v / FPS for v in T["sweep"]["down"]]
add(scan(u1 - u0, 220, 1320, 0.035), u0, -0.2); add(whoosh(u1 - u0, 1500, 9000, 0.045, 0.8), u0, 0.2)
add(scan(d1 - d0, 1320, 330, 0.022), d0, 0.2); add(whoosh(d1 - d0, 8000, 1200, 0.03, 0.3), d0, -0.2)
add(whoosh(1.1, 200, 1800, 0.13, 0.75), sh["explode"] - 0.75, 0); add(impact(), sh["explode"] + 0.15, 0, 0.55)
add(whoosh(1.2, 2500, 300, 0.07, 0.25), sh["assemble"], 0)
add(whoosh(0.9, 250, 2200, 0.10, 0.8), sh["hero"] - 0.75, 0); add(impact(), sh["hero"] + 0.02, 0, 0.6)

# ---- part movement swishes on explode, clicks on assembly
for i, e in enumerate(T["explode_starts"]):
    add(whoosh(0.45, 900, 3500, 0.02 + 0.02 * e["heavy"], 0.4), e["frame"] / FPS, ((i * 37) % 11 - 5) / 7)
def metal_click(heavy):
    n = int(0.5 * SR); x = np.arange(n) / SR; base = 2400 - 1500 * heavy; s = np.zeros(n)
    for m, dcy in ((1, 0.05), (2.76, 0.035), (5.4, 0.02), (8.93, 0.012)): s += np.sin(2 * np.pi * base * m * x + rng.uniform(0, 6)) * np.exp(-x / (dcy * (0.6 + heavy)))
    s += filt(rng.standard_normal(n), lo=3000) * np.exp(-x / 0.004) * 1.5
    s += np.sin(2 * np.pi * (90 + 60 * (1 - heavy)) * x) * np.exp(-x / 0.05) * 2.2 * heavy
    return s
def wood_knock():
    n = int(0.3 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * 410 * x) * np.exp(-x / 0.025) + 0.6 * np.sin(2 * np.pi * 980 * x) * np.exp(-x / 0.012) + filt(rng.standard_normal(n), lo=1500, hi=5000) * np.exp(-x / 0.003)) * 1.6
def plastic_tick():
    n = int(0.2 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1700 * x) * np.exp(-x / 0.008) + filt(rng.standard_normal(n), lo=2500) * np.exp(-x / 0.003)) * 1.4
SOFT = {"Portafilter": wood_knock, "Hopper": plastic_tick, "HopperLid": plastic_tick, "WaterTank": plastic_tick, "TankLid": plastic_tick, "Display": plastic_tick, "DosingCup": plastic_tick, "Scales": plastic_tick}
for i, c in enumerate(T["clicks"]):
    s = SOFT[c["part"]]() if c["part"] in SOFT else metal_click(c["heavy"])
    add(s, c["frame"] / FPS - 0.004, ((i * 53) % 9 - 4) / 6, 0.055 + 0.07 * c["heavy"])
last = max(c["frame"] for c in T["clicks"]) / FPS
add(metal_click(1.0), last + 0.03, 0, 0.12)

# ---- room: short reverb, master
ir_n = int(1.6 * SR); ir = rng.standard_normal((2, ir_n)) * np.exp(-np.arange(ir_n) / SR / 0.35); ir = np.array([filt(c, lo=200, hi=6000) for c in ir]) * 0.02
wl = fftconvolve(L, ir[0])[:N]; wr = fftconvolve(R, ir[1])[:N]
L2 = L + 0.5 * wl; R2 = R + 0.5 * wr
fade = sm(t, 0, 0.15) * (1 - sm(t, DUR - 0.9, DUR - 0.02))
st = np.stack([L2, R2], 1) * fade[:, None]; st = filt(st.T, lo=24).T
st *= 0.16 / np.sqrt((st ** 2).mean()); st = np.tanh(st * 1.1) / 1.1; st *= min(1.0, 0.89 / np.abs(st).max())
wavfile.write(sys.argv[2], SR, (st * 32767).astype(np.int16)); print("audio ok", DUR, "s  rms", float(np.sqrt((st ** 2).mean())))
