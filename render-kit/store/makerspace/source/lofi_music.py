"""An original calm lo-fi track for Kerf's night-shift loop: exactly 60 s, loops seamlessly.
80 bpm, 20 bars (5 x a 4-bar Fmaj7-Em7-Dm7-Cmaj7 progression), soft electric piano, round bass,
dusty drums, a few bell notes, vinyl crackle and quiet snowy-night room tone, plus soft workshop sounds
that follow Kerf (pencil, saw, sanding, a printer beep). Everything is synthesized here; nothing is sampled.
python3 lofi_music.py out.wav
"""
import sys, wave, math
import numpy as np

SR = 48000
L = 60.0
N = int(SR * L)
BPM = 80
BEAT = 60 / BPM
rng = np.random.default_rng(80)
mix = np.zeros((2, N + SR * 4))          # extra tail, folded back onto the start for a seamless loop


def add(sig, t0, pan=0.0, gain=1.0):
    i0 = int(round(t0 * SR)) % N
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    n = min(len(sig), mix.shape[1] - i0)
    mix[0, i0:i0 + n] += sig[:n] * gain * l
    mix[1, i0:i0 + n] += sig[:n] * gain * r


def midi(m): return 440.0 * 2 ** ((m - 69) / 12)


def ep_note(freq, dur, vel=0.5):
    t = np.arange(int(SR * (dur + 1.5))) / SR
    env = np.exp(-t * 1.6) * np.minimum(1, t * 200)
    env[int(SR * dur):] *= np.exp(-(t[int(SR * dur):] - dur) * 6)
    trem = 1 + 0.12 * np.sin(TAU * 4.2 * t)
    s = (np.sin(TAU * freq * t) + 0.35 * np.sin(TAU * 2 * freq * t) * np.exp(-t * 3) + 0.12 * np.sin(TAU * 3 * freq * t) * np.exp(-t * 5)
         + 0.5 * np.sin(TAU * freq * 1.003 * t))
    return s * env * trem * vel


def bell(freq, vel=0.25):
    t = np.arange(int(SR * 2.5)) / SR
    return (np.sin(TAU * freq * t) + 0.3 * np.sin(TAU * 2.76 * freq * t) * np.exp(-t * 4)) * np.exp(-t * 2.2) * np.minimum(1, t * 400) * vel


def bass(freq, dur, vel=0.5):
    t = np.arange(int(SR * (dur + 0.3))) / SR
    env = np.minimum(1, t * 80) * np.exp(-t * 0.9)
    env[int(SR * dur):] *= np.exp(-(t[int(SR * dur):] - dur) * 18)
    return (np.sin(TAU * freq * t) + 0.2 * np.sin(TAU * 2 * freq * t)) * env * vel


def kick():
    t = np.arange(int(SR * 0.45)) / SR
    f = 110 * np.exp(-t * 18) + 45
    return np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t * 7)


def snare():
    t = np.arange(int(SR * 0.3)) / SR
    nz = rng.standard_normal(len(t)); nz = np.convolve(nz, [0.5, -0.5], mode="same")
    return (0.6 * nz * np.exp(-t * 16) + 0.5 * np.sin(TAU * 190 * t) * np.exp(-t * 22))


def hat():
    t = np.arange(int(SR * 0.08)) / SR
    nz = rng.standard_normal(len(t)); nz = nz - np.convolve(nz, np.ones(6) / 6, mode="same")
    return nz * np.exp(-t * 60)


TAU = 2 * math.pi
CHORDS = [  # (root midi, chord tones midi)
    (41, [53, 57, 60, 64]),   # Fmaj7
    (40, [52, 55, 59, 62]),   # Em7
    (38, [50, 53, 57, 60]),   # Dm7
    (36, [48, 52, 55, 59]),   # Cmaj7
]
PENTA = [72, 74, 76, 79, 81, 84]
for bar in range(20):
    t_bar = bar * 4 * BEAT
    root, tones = CHORDS[bar % 4]
    # electric piano: on 1 and on the "and" of 2, slightly rolled
    for hit, dur in ((0.0, 1.4), (1.5, 2.3)):
        for k, m in enumerate(tones):
            add(ep_note(midi(m), dur * BEAT, 0.16), t_bar + hit * BEAT + k * 0.012, pan=-0.25 + 0.17 * k)
    # bass
    add(bass(midi(root), 1.8 * BEAT, 0.55), t_bar)
    add(bass(midi(root + (7 if bar % 2 else 12)), 1.2 * BEAT, 0.4), t_bar + 2.5 * BEAT)
    # drums (dusty and quiet; a lighter first bar of each 4 keeps it breathing)
    add(kick(), t_bar, gain=0.55); add(kick(), t_bar + 2.5 * BEAT, gain=0.45)
    if bar % 4 != 0 or bar == 0:
        add(snare(), t_bar + BEAT, gain=0.22); add(snare(), t_bar + 3 * BEAT, gain=0.22)
    for e in range(8):
        sw = 0.08 * BEAT if e % 2 else 0.0
        add(hat(), t_bar + e * 0.5 * BEAT + sw, pan=0.3, gain=0.05 + 0.03 * (e % 2 == 0))
    # a few bell notes, sparse
    rb = np.random.default_rng(bar * 7 + 3)
    for k in range(rb.integers(1, 3)):
        m = PENTA[rb.integers(0, len(PENTA))]
        add(bell(midi(m), 0.11), t_bar + rb.choice([0.5, 1.0, 2.0, 3.0, 3.5]) * BEAT, pan=0.35)

# vinyl crackle and quiet room tone (snowy-night hush), both seamless
noise = rng.standard_normal((2, N))
brown = np.cumsum(noise, axis=1); brown -= np.linspace(brown[:, :1], brown[:, -1:], N, axis=1).reshape(2, N)
brown /= np.max(np.abs(brown)) + 1e-9
room = brown * 0.05 * (1 + 0.3 * np.sin(TAU * 3 * np.arange(N) / N))
mix[:, :N] += room
for _ in range(900):
    i = rng.integers(0, N - 200); ch = rng.integers(0, 2)
    mix[ch, i:i + 30] += rng.uniform(0.02, 0.07) * np.exp(-np.arange(30) / 6) * rng.choice([-1, 1])
hiss = rng.standard_normal((2, N)) * 0.006
mix[:, :N] += hiss

# soft workshop sounds that follow Kerf (12 fps drawing timeline from lofi2d.py)
def soft_noise(dur, lo, gain):
    t = np.arange(int(SR * dur)) / SR
    nz = rng.standard_normal(len(t)); k = max(1, int(SR / lo)); nz = nz - np.convolve(nz, np.ones(k) / k, mode="same")
    nz = np.convolve(nz, np.ones(8) / 8, mode="same")
    return nz * np.sin(np.pi * t / dur) ** 1.5 * gain


fr = lambda f: f / 12.0
for u in range(0, 138, 13):                   # pencil strokes while drawing plans (frames 12-150)
    if not (40 <= u < 58 or 100 <= u < 118): add(soft_noise(0.35, 3000, 0.03), fr(12 + u), pan=-0.2)
add(soft_noise(0.9, 2500, 0.025), fr(252), pan=0.0)                 # tape measure
for u in range(0, 110, 11): add(soft_noise(0.42, 900, 0.07), fr(330 + u), pan=0.1)        # saw strokes
for u in range(0, 85, 7): add(soft_noise(0.3, 1500, 0.035), fr(450 + u), pan=0.05)        # sanding
for fb in (242, 444): add(kick()[: SR // 6] * 0.15, fr(fb), pan=0.0)                      # board set down, cut falls
t = np.arange(int(SR * 0.18)) / SR
add(np.sin(TAU * 1320 * t) * np.exp(-t * 18) * 0.05, fr(658), pan=0.3)                    # printer beep
add(np.sin(TAU * 1760 * t) * np.exp(-t * 18) * 0.04, fr(661), pan=0.3)

# fold the tail back onto the start: the end flows straight into the beginning
mix[:, :mix.shape[1] - N] += mix[:, N:]
out = mix[:, :N]
# gentle low-pass for the warm, dusty sound, done in the frequency domain (circular, so the loop point stays clean)
spec = np.fft.rfft(out, axis=1)
fq = np.fft.rfftfreq(N, 1 / SR)
spec *= 1 / (1 + (fq / 5200.0) ** 4)
out = np.fft.irfft(spec, n=N, axis=1)
out = np.tanh(out * 1.4) * 0.8
out /= np.max(np.abs(out)) / 0.89
pcm = (out.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", sys.argv[1], round(len(pcm) / SR, 3), "s")
