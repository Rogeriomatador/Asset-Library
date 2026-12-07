import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
import os, math

rng = np.random.default_rng(7)
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)

def grid(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1

def fbm(n, octaves=6, seed=0, base=4):
    r = np.random.default_rng(seed)
    acc = np.zeros((n, n), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        f = base * 2 ** o
        small = r.random((f + 3, f + 3)).astype(np.float32)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        coords = [yy / n * f + 1, xx / n * f + 1]
        layer = map_coordinates(small, coords, order=3, mode="wrap")
        acc += layer * amp; tot += amp; amp *= 0.5
    acc /= tot
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc

def save(name, alpha, rgb=None):
    alpha = np.clip(alpha, 0, 1)
    n = alpha.shape[0]
    if rgb is None:
        rgb = np.ones((n, alpha.shape[1], 3), np.float32)
    img = np.dstack([np.clip(rgb, 0, 1), alpha])
    Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

N = 512

# 1 fumaca suave: puff com bordas quebradas e interior com volume
def puff(n, seed, dissolve=0.0, grow=1.0):
    x, y = grid(n)
    r = np.sqrt(x * x + y * y) / grow
    nz = fbm(n, 6, seed, 3)
    nz2 = fbm(n, 5, seed + 11, 6)
    edge = 0.78 + (nz - 0.5) * 0.55
    mask = smooth((edge - r) / 0.35)
    dens = mask * (0.55 + 0.6 * nz2)
    dens = dens * smooth((nz2 + nz * 0.6 - dissolve * 1.3 - 0.05) / 0.35) if dissolve > 0 else dens
    shade = 0.72 + 0.28 * smooth((-y * 0.6 - x * 0.25 + nz * 0.6))  # luz de cima
    rgb = np.dstack([shade] * 3)
    return np.clip(dens, 0, 1), rgb

a, rgb = puff(N, 1); save("fumaca_suave", a, rgb)

# 2 fumaca flipbook 4x4 (1024): nasce, cresce, dissolve
F = 256
sheet_a = np.zeros((1024, 1024), np.float32); sheet_rgb = np.zeros((1024, 1024, 3), np.float32)
for i in range(16):
    t = i / 15
    a, rgb = puff(F, 21, dissolve=t ** 1.4, grow=0.55 + 0.5 * smooth(t * 1.6))
    a *= (1 - 0.15 * t)
    r, c = divmod(i, 4)
    sheet_a[r*F:(r+1)*F, c*F:(c+1)*F] = a
    sheet_rgb[r*F:(r+1)*F, c*F:(c+1)*F] = rgb
save("fumaca_flipbook4x4", sheet_a, sheet_rgb)

# 3 vento em arco: meia-lua fina com fios internos e pontas afinadas
def wind_arc(n, seed, strands=5):
    x, y = grid(n)
    ang = np.arctan2(y, x)  # -pi..pi
    r = np.sqrt(x * x + y * y)
    span = (ang + math.pi) / (2 * math.pi)  # 0..1
    taper = np.clip(np.sin(np.clip((span - 0.15) / 0.7, 0, 1) * math.pi),0,1) ** 1.3
    acc = np.zeros_like(x)
    rr = np.random.default_rng(seed)
    for s in range(strands):
        rad = 0.55 + rr.random() * 0.3
        w = 0.012 + rr.random() * 0.03
        off = (rr.random() - 0.5) * 0.3
        local = np.clip(((span - 0.15 - off * 0.2) / 0.7), 0, 1)
        t2 = np.clip(np.sin(local * math.pi),0,1) ** (1 + rr.random() * 2)
        band = np.exp(-((r - rad - (span - 0.5) * 0.08) / w) ** 2)
        acc += band * t2 * (0.5 + rr.random() * 0.5)
    noise = fbm(n, 4, seed, 8)
    acc *= (0.65 + 0.5 * noise) * taper
    acc[y > 0.25] *= smooth((0.6 - y[y > 0.25]) / 0.35)
    return np.clip(acc, 0, 1)
save("vento_arco", wind_arc(N, 3))

# 4 linha de velocidade (para Orientation=VelocityParallel)
x, y = grid(N)
streak = np.exp(-(y / 0.06) ** 2) * smooth((1 - np.abs(x)) / 0.9) ** 1.5
core = np.exp(-(y / 0.018) ** 2) * smooth((0.8 - np.abs(x)) / 0.6)
save("vento_linha", np.clip(streak * 0.55 + core, 0, 1))

# 5 anel de choque com quebras
x, y = grid(N)
r = np.sqrt(x*x+y*y); ang = np.arctan2(y, x)
nz = fbm(N, 5, 9, 6)
ring = np.exp(-((r - 0.78) / 0.055) ** 2) + 0.45 * np.exp(-((r - 0.7) / 0.13) ** 2)
ring *= 0.55 + 0.7 * nz
inner = smooth((r - 0.2) / 0.5) * 0.12 * nz
save("anel_choque", np.clip(ring + inner, 0, 1))

# 6 corte em meia-lua: borda externa dura, interior em degradê
x, y = grid(N)
c1 = np.sqrt(x*x + (y+0.05)**2); c2 = np.sqrt((x)**2 + (y+0.32)**2)
lune = (c1 < 0.86) & (c2 > 0.78)
dist_out = np.clip((0.86 - c1) / 0.04, 0, 1)
grad = np.clip((c2 - 0.78) / 0.25, 0, 1)
ang = np.arctan2(-(y+0.05), x)
ends = smooth(np.sin(np.clip((ang) / math.pi, 0, 1) * math.pi) * 1.4)
slash = lune * dist_out * (1 - grad * 0.75) * ends
edge = lune * np.exp(-((0.86 - c1) / 0.018) ** 2) * ends
save("corte_lua", gaussian_filter(np.clip(slash * 0.7 + edge, 0, 1), 1.2))

# 7 faisca estrela (4 pontas com glint)
x, y = grid(N)
r = np.sqrt(x*x+y*y)
core = np.exp(-(r / 0.08) ** 2)
glow = np.exp(-(r / 0.35) ** 2) * 0.35
rayH = np.exp(-(y / 0.012) ** 2) * np.exp(-(np.abs(x) / 0.55) ** 1.4)
rayV = np.exp(-(x / 0.012) ** 2) * np.exp(-(np.abs(y) / 0.55) ** 1.4)
xd, yd = (x + y) / 1.414, (x - y) / 1.414
rayD = (np.exp(-(yd / 0.01) ** 2) * np.exp(-(np.abs(xd) / 0.25) ** 1.4) + np.exp(-(xd / 0.01) ** 2) * np.exp(-(np.abs(yd) / 0.25) ** 1.4)) * 0.5
save("faisca_estrela", np.clip(core + glow + rayH + rayV + rayD, 0, 1))

# 8 brilho suave
save("brilho_suave", np.exp(-(r / 0.42) ** 2.2))

# 9 raio ramificado
def bolt(n, seed):
    img = np.zeros((n, n), np.float32)
    rr = np.random.default_rng(seed)
    def draw(x0, y0, x1, y1, w, depth):
        pts = [(x0, y0)]
        steps = 24
        for i in range(1, steps + 1):
            t = i / steps
            px = x0 + (x1 - x0) * t + (rr.random() - 0.5) * n * 0.06 * (1 - abs(t - 0.5))
            py = y0 + (y1 - y0) * t + (rr.random() - 0.5) * n * 0.06 * (1 - abs(t - 0.5))
            pts.append((px, py))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            for k in np.linspace(0, 1, 12):
                cx, cy = int(ax + (bx - ax) * k), int(ay + (by - ay) * k)
                if 0 <= cx < n and 0 <= cy < n:
                    img[cy, cx] = max(img[cy, cx], w)
            if depth > 0 and rr.random() < 0.12:
                ang = math.atan2(by - ay, bx - ax) + (rr.random() - 0.5) * 1.6
                L = n * (0.1 + rr.random() * 0.18)
                draw(bx, by, bx + math.cos(ang) * L, by + math.sin(ang) * L, w * 0.6, depth - 1)
    draw(n * 0.08, n * 0.5, n * 0.92, n * 0.5, 1.0, 2)
    core = gaussian_filter(img, 1.0) * 3
    glow = gaussian_filter(img, 6) * 7
    return np.clip(core + glow, 0, 1)
save("raio", bolt(N, 5))

# 10 chama (língua de fogo com ruído subindo)
x, y = grid(N)
nz = fbm(N, 6, 13, 4)
xx = x + (nz - 0.5) * 0.5 * (1 - y) * 0.5
width = 0.45 * smooth((y + 1.0) / 1.2) * (1 - smooth((y - 0.35) / 0.65)) + 0.02
yy = -y
shape = smooth((width * (1.0 + (1 - (yy + 1) / 2) * 0.2) - np.abs(xx)) / 0.12)
top = smooth((0.95 - yy - (nz - 0.5) * 0.5) / 0.4)
bottom = smooth((yy + 0.9) / 0.25)
flame = shape * top * bottom * (0.6 + 0.6 * nz)
# x-> invertido para chama apontar para cima
flame = flame[::-1]
save("chama", np.clip(flame, 0, 1))

# 11 poeira granulada
x, y = grid(N)
r = np.sqrt(x*x+y*y)
grains = (rng.random((N, N)) > 0.985).astype(np.float32)
grains = gaussian_filter(grains, 1.0) * 6
cloud = fbm(N, 5, 31, 4)
mask = smooth((0.85 + (cloud - 0.5) * 0.5 - r) / 0.4)
save("poeira", np.clip((cloud * 0.55 + grains) * mask, 0, 1))

# 12 espiral (vórtice do rasengan)
x, y = grid(N)
r = np.sqrt(x*x+y*y); ang = np.arctan2(y, x)
arms = 4
sp = np.sin(arms * ang + r * 14.0)
band = smooth((sp - 0.35) / 0.65)
fall = smooth((0.95 - r) / 0.5) * smooth(r / 0.15)
nz = fbm(N, 4, 41, 6)
save("espiral", np.clip(band * fall * (0.6 + 0.6 * nz), 0, 1))

# 13 cristal de gelo (estilhaço)
x, y = grid(N)
shard = np.zeros_like(x)
rr = np.random.default_rng(51)
for k in range(5):
    a = rr.random() * math.pi
    L = 0.5 + rr.random() * 0.45; w = 0.05 + rr.random() * 0.06
    u = x * math.cos(a) + y * math.sin(a); v = -x * math.sin(a) + y * math.cos(a)
    s = smooth((w * (1 - np.abs(u) / L) - np.abs(v)) / 0.01) * (np.abs(u) < L)
    facet = 0.6 + 0.4 * (v > 0)
    shard = np.maximum(shard, s * facet)
save("cristal", np.clip(shard + gaussian_filter(shard, 8) * 0.6, 0, 1))

# 14 folha
x, y = grid(N)
u, v = x / 0.85, y / 0.42
leaf = smooth((1 - (u ** 2 + (v / (1 - 0.25 * u)) ** 2)) / 0.08)
vein = np.exp(-(y / 0.012) ** 2) * (np.abs(x) < 0.82)
side = np.zeros_like(x)
for k in np.linspace(-0.6, 0.6, 7):
    side += np.exp(-((y - np.abs(x - k) * 0.6 * np.sign(y + 1e-6)) / 0.01) ** 2) * (np.abs(x - k) < 0.25) * (x > k)
shade = 0.85 - 0.25 * vein - 0.12 * np.clip(side, 0, 1)
save("folha", leaf, np.dstack([shade] * 3))

# 15 explosao flipbook 4x4: núcleo quente que vira fumaça (rgb claro -> cinza)
sheet_a = np.zeros((1024, 1024), np.float32); sheet_rgb = np.zeros((1024, 1024, 3), np.float32)
for i in range(16):
    t = i / 15
    a, rgb = puff(F, 61, dissolve=max(0, t - 0.25) ** 1.2, grow=0.35 + 0.7 * smooth(t * 1.4))
    xg, yg = grid(F); rg = np.sqrt(xg*xg+yg*yg)
    heat = np.clip(1 - t * 1.6, 0, 1) * smooth((0.6 - rg) / 0.5)
    lum = rgb[..., 0] * (1 - heat) + heat
    rgb2 = np.dstack([lum, lum, lum])
    r_, c_ = divmod(i, 4)
    sheet_a[r_*F:(r_+1)*F, c_*F:(c_+1)*F] = np.clip(a + heat * 0.4, 0, 1)
    sheet_rgb[r_*F:(r_+1)*F, c_*F:(c_+1)*F] = rgb2
save("explosao_flipbook4x4", sheet_a, sheet_rgb)

# 16 linhas de impacto para a tela (radial, centro vazio)
M = 1024
x, y = grid(M)
r = np.sqrt(x*x+y*y); ang = np.arctan2(y, x)
lines = np.zeros_like(x)
rr = np.random.default_rng(71)
for k in range(160):
    a0 = rr.random() * 2 * math.pi; w = 0.002 + rr.random() * 0.01
    d = np.abs(np.angle(np.exp(1j * (ang - a0))))
    start = 0.35 + rr.random() * 0.4
    lines += np.exp(-(d / w) ** 2) * smooth((r - start) / 0.25) * (0.5 + rr.random() * 0.5)
lines = np.clip(lines, 0, 1) * smooth((r - 0.3) / 0.4)
save("linhas_impacto", lines)

# 17 rachadura de chão (decal)
img = np.zeros((N, N), np.float32)
rr = np.random.default_rng(81)
def crack(x0, y0, ang, L, w, depth):
    x1, y1 = x0, y0
    steps = int(L / 6)
    for s in range(steps):
        ang += (rr.random() - 0.5) * 0.6
        x2, y2 = x1 + math.cos(ang) * 6, y1 + math.sin(ang) * 6
        for k in np.linspace(0, 1, 8):
            cx, cy = int(x1 + (x2 - x1) * k), int(y1 + (y2 - y1) * k)
            if 0 <= cx < N and 0 <= cy < N:
                ww = max(1, int(w * (1 - s / steps)))
                img[max(0, cy-ww):cy+ww+1, max(0, cx-ww):cx+ww+1] = 1
        if depth > 0 and rr.random() < 0.09:
            crack(x2, y2, ang + (rr.random() - 0.5) * 1.8, L * 0.45, w * 0.6, depth - 1)
        x1, y1 = x2, y2
for k in range(9):
    crack(N/2, N/2, k / 9 * 2 * math.pi + rr.random() * 0.4, N * (0.32 + rr.random() * 0.15), 3.5, 2)
xx, yy = grid(N); rr2 = np.sqrt(xx*xx+yy*yy)
center = smooth((0.16 - rr2) / 0.1) * 0.9
cr = np.clip(gaussian_filter(img, 0.8) + center, 0, 1)
save("rachadura", cr, np.zeros((N, N, 3), np.float32))

print(sorted(os.listdir(OUT)))
