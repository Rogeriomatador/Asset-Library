exec(open('gen.py').read().split('# 1 fumaca suave')[0])
x, y = grid(N)
up = (1 - y) / 2          # 0 base (embaixo) .. 1 topo
nz = fbm(N, 6, 13, 4); nz2 = fbm(N, 5, 17, 8)
xw = x + (nz - 0.5) * 0.45 * up
prof = 0.42 * (1 - up) ** 0.8 * smooth(up / 0.18)   # base larga, topo fino
body = smooth((prof - np.abs(xw)) / 0.05)
tips = smooth((0.92 + (nz2 - 0.5) * 0.5 - up) / 0.2)
inner = smooth((prof * 0.45 - np.abs(xw)) / 0.08) * smooth((0.6 - up) / 0.3)
flame = body * tips * (0.5 + 0.5 * nz2) + inner * 0.55
save("chama", np.clip(flame, 0, 1))
