exec(open('gen.py').read().split('# 1 fumaca suave')[0])
# anel: cortar fora do círculo
x, y = grid(N); r = np.sqrt(x*x+y*y)
nz = fbm(N, 5, 9, 6)
ring = np.exp(-((r - 0.78) / 0.05) ** 2) + 0.4 * np.exp(-((r - 0.68) / 0.12) ** 2)
ring *= (0.5 + 0.75 * nz) * smooth((0.97 - r) / 0.08)
save("anel_choque", np.clip(ring, 0, 1))

# corte em meia-lua: região entre dois círculos deslocados
cx = np.sqrt(x*x + (y-0.25)**2)          # externo
ci = np.sqrt(x*x + (y-0.48)**2)          # interno (deslocado para baixo)
inside = smooth((0.9 - cx) / 0.02) * smooth((ci - 0.85) / 0.02)
thick = np.clip((ci - 0.85) / 0.3, 0, 1)  # 0 na borda interna
ang = np.arctan2(-(y-0.25), x)            # topo = pi/2
ends = smooth(np.clip(np.sin(np.clip(ang,0,math.pi)),0,1)*1.6)
edge = np.exp(-((0.9 - cx) / 0.02) ** 2) * smooth((ci - 0.85)/0.02)
slash = inside * (0.25 + 0.75*thick) * ends + edge*ends
save("corte_lua", gaussian_filter(np.clip(slash,0,1), 1.0))

# chama: gota alongada com língua ondulada
yy = -y   # para cima positivo
nz = fbm(N, 6, 13, 4); nz2 = fbm(N, 5, 17, 8)
xw = x + (nz-0.5)*0.35*smooth((yy+0.6)/1.4)
prof = 0.42*np.sqrt(np.clip((1-yy)/1.8,0,1))*smooth((yy+0.95)/0.35)
body = smooth((prof - np.abs(xw)) / 0.06)
tips = smooth((0.85 + (nz2-0.5)*0.6 - yy)/0.25)
inner = smooth((prof*0.45 - np.abs(xw))/0.08)
flame = body*tips*(0.55+0.45*nz2) + inner*tips*0.5
save("chama", np.clip(flame,0,1))

# raio: menos estourado
exec(open('gen.py').read().split('# 9 raio ramificado')[1].split('save("raio"')[0])
def bolt2(n, seed):
    import numpy as _np
    global bolt
    b = bolt.__code__
    return None
