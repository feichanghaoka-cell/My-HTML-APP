"""Parametric part definitions for the Meraki Gen 2 espresso machine (units: mm).
Axes: +X right, -Y front (toward user), +Z up.  Origin: centre of footprint on the table.
Official figures: envelope 370 x 370 x 415 mm, display dia 70 mm (2.76 in) tilted 60 deg, 58 mm portafilter,
steam tower dia ~115 mm.  Everything else is estimated from the retailer photos."""
import math

def rbox(c, s, r=0.0, mat="white"):      # box, vertical edges rounded with radius r
    return dict(t="rbox", c=c, s=s, r=r, mat=mat)
def cyl(p0, p1, r, mat="stainless"):     # cylinder between two points
    return dict(t="cyl", p0=p0, p1=p1, r=r, mat=mat)
def sph(c, r, mat="chrome"):
    return dict(t="sph", c=c, r=r, mat=mat)
def disc(c, r, n, up, img, mat):         # textured disc, normal n, texture-up vector
    return dict(t="disc", c=c, r=r, n=n, up=up, img=img, mat=mat)
def tube(pts, r, mat="chrome"):          # bent tube = cylinders + ball joints
    out = []
    for a, b in zip(pts[:-1], pts[1:]): out.append(cyl(a, b, r, mat))
    for p in pts[1:-1]: out.append(sph(p, r, mat))
    return out

BW, BD = 370.0, 340.0            # base footprint
GR = (-120.0, 25.0)              # grinder tower axis
GC = (-120.0, -52.0)             # grinder chute / dosing cup axis
BG = (10.0, -45.0)               # brew group axis
ST = (125.0, 31.0)               # steam tower axis
TK = (0.0, 124.0)                # water tank centre
HD = (0.5, -0.866)               # portafilter handle direction (30 deg to the right of straight-out)
DN = (0.0, -0.866, 0.5)          # display normal (60 deg tilt)
DC = (10.0, -14.0, 376.0)        # display centre

def along(o, d, s, z): return (o[0] + d[0] * s, o[1] + d[1] * s, z)

# swan-neck steam wand: up from the tower lid, over, and down in front
_w0, _w1 = (ST[0], ST[1] + 14, 0), (100.0, -76.0, 0)
_arc = [(_w0[0] + (_w1[0] - _w0[0]) * (0.5 - 0.5 * math.cos(a)), _w0[1] + (_w1[1] - _w0[1]) * (0.5 - 0.5 * math.cos(a)), 362 + 44 * math.sin(a))
        for a in [math.pi * i / 12 for i in range(13)]]
WAND = [(_w0[0], _w0[1], 324)] + _arc + [(100.0, -76.0, 152)]

_ribs = [rbox((0, 0, 4.5 + 8 * i), (BW, BD, 5), 42, "white") for i in range(5)]

PARTS = [
 dict(name="Base", explode=(0, 0, 0), order=0, heavy=1.0, prims=[
    rbox((0, 0, 21), (BW - 7, BD - 7, 42), 39, "white"), *_ribs,
    rbox((0, 0, 41.5), (BW, BD, 5), 42, "white"),
    cyl((-150, -135, -5), (-150, -135, 0), 13, "rubber"), cyl((150, -135, -5), (150, -135, 0), 13, "rubber"),
    cyl((-150, 135, -5), (-150, 135, 0), 13, "rubber"),  cyl((150, 135, -5), (150, 135, 0), 13, "rubber"),
    cyl((BG[0], 38, 44), (BG[0], 38, 216), 40, "white"),            # brew column (fixed to the base)
 ]),
 dict(name="DripGrate", explode=(0, -160, 14), order=1, heavy=0.4, prims=[
    rbox((52, -91, 45.5), (248, 140, 3), 18, "grate"),
 ]),
 dict(name="Scales", explode=(0, -160, 58), order=2, heavy=0.25, prims=[
    cyl((BG[0], -62, 47), (BG[0], -62, 55), 41, "black"), cyl((BG[0], -62, 55), (BG[0], -62, 56), 37, "scale_top"),
    cyl((GC[0], GC[1], 44), (GC[0], GC[1], 50), 33, "black"),
 ]),
 dict(name="DosingCup", explode=(0, -125, 0), order=3, heavy=0.25, prims=[
    cyl((GC[0], GC[1], 50), (GC[0], GC[1], 112), 27, "white"),
    cyl((GC[0], GC[1], 112), (GC[0], GC[1], 116), 30, "chrome"),
 ]),
 dict(name="Portafilter", explode=(55, -105, -22), order=4, heavy=0.5, prims=[
    cyl((BG[0], BG[1], 170), (BG[0], BG[1], 197), 36, "chrome"),
    rbox((BG[0], BG[1], 163), (30, 20, 14), 6, "chrome"),
    cyl((BG[0] - 8, BG[1], 148), (BG[0] - 8, BG[1], 157), 4.2, "chrome"), cyl((BG[0] + 8, BG[1], 148), (BG[0] + 8, BG[1], 157), 4.2, "chrome"),
    cyl(along(BG, HD, 34, 186), along(BG, HD, 58, 184), 8.5, "chrome"),
    cyl(along(BG, HD, 58, 184), along(BG, HD, 66, 183.5), 12.5, "chrome"),
    cyl(along(BG, HD, 66, 183.5), along(BG, HD, 158, 176), 14, "walnut"),
    sph(along(BG, HD, 158, 176), 14, "walnut"),
 ]),
 dict(name="GrinderMotor_Burrs", explode=(0, 0, 0), order=4.5, heavy=0.7, prims=[
    cyl((GR[0], GR[1], 46), (GR[0], GR[1], 170), 36, "motor"),
    cyl((GR[0], GR[1], 170), (GR[0], GR[1], 180), 30, "dark_metal"),
    cyl((GR[0], GR[1], 180), (GR[0], GR[1], 212), 24, "brass"),
    cyl((GR[0], GR[1], 212), (GR[0], GR[1], 240), 19, "stainless"),
 ]),
 dict(name="SteamBoiler", explode=(0, 0, 0), order=4.7, heavy=0.8, prims=[
    cyl((ST[0], ST[1], 50), (ST[0], ST[1], 235), 39, "boiler"),
    cyl((ST[0], ST[1], 235), (ST[0], ST[1], 243), 31, "brass"),
    cyl((ST[0] + 12, ST[1], 243), (ST[0] + 12, ST[1], 268), 5, "brass"),
    cyl((ST[0] - 14, ST[1] + 6, 243), (ST[0] - 14, ST[1] + 6, 290), 3, "copper"),
 ]),
 dict(name="BrewBoiler_Group", explode=(0, 0, 85), order=5, heavy=0.8, prims=[
    cyl((BG[0], BG[1], 197.5), (BG[0], BG[1], 217), 41, "chrome"),
    cyl((BG[0], BG[1], 204), (BG[0], BG[1], 210), 42.5, "stainless"),
    cyl((BG[0], BG[1], 219), (BG[0], BG[1], 292), 32, "boiler"),
    cyl((BG[0], BG[1], 292), (BG[0], BG[1], 299), 26, "brass"),
    cyl((BG[0] + 12, BG[1], 299), (BG[0] + 12, BG[1], 306), 5, "brass"),
 ]),
 dict(name="WaterTankBase", explode=(0, 150, 0), order=6, heavy=0.7, prims=[
    rbox((TK[0], TK[1], 99), (300, 84, 110), 42, "white"),
 ]),
 dict(name="WaterTank", explode=(0, 150, 125), order=7, heavy=0.6, prims=[
    rbox((TK[0], TK[1], 240), (296, 80, 172), 40, "ribbed_clear"),
 ]),
 dict(name="TankLid", explode=(0, 150, 205), order=8, heavy=0.3, prims=[
    rbox((TK[0], TK[1], 330), (300, 84, 8), 42, "white"),
 ]),
 dict(name="GrinderShell", explode=(0, 0, 205), order=9, heavy=0.8, prims=[
    cyl((GR[0], GR[1], 44), (GR[0], GR[1], 252), 50, "white"),
    rbox((GC[0], -30, 226), (30, 40, 26), 8, "white"),
    cyl((GC[0], GC[1], 150), (GC[0], GC[1], 232), 17.5, "chrome"),
    cyl((GC[0], GC[1], 146), (GC[0], GC[1], 150), 21, "chrome"),
    cyl((GC[0], GC[1], 232), (GC[0], GC[1], 240), 20, "white"),
 ]),
 dict(name="SteamShell", explode=(0, 0, 235), order=10, heavy=0.9, prims=[
    cyl((ST[0], ST[1], 44), (ST[0], ST[1], 318), 51, "white"),
 ]),
 dict(name="BrewHead", explode=(0, 0, 215), order=11, heavy=1.0, prims=[
    rbox((BG[0], -20, 263), (114, 156, 94), 57, "white"),
    cyl((BG[0], -96.5, 290), (BG[0], -98.6, 290), 2.0, "led"), cyl((BG[0], -96.5, 280), (BG[0], -98.6, 280), 2.0, "led"),
    cyl((BG[0], -96.5, 270), (BG[0], -98.6, 270), 2.0, "led"), rbox((BG[0], -97.6, 256), (4, 2, 9), 0, "led"),
 ]),
 dict(name="HeadCap", explode=(0, 0, 275), order=12, heavy=0.4, prims=[
    rbox((BG[0], -20, 314), (118, 160, 8), 59, "white"),
    rbox((BG[0] - 52, -78, 309), (10, 14, 14), 3, "white"),
 ]),
 dict(name="Display", explode=(0, -40, 335), order=13, heavy=0.35, prims=[
    cyl((DC[0], -4, 316), (DC[0], -7, 366), 13, "white"),
    cyl((DC[0] - DN[0] * 9, DC[1] - DN[1] * 9, DC[2] - DN[2] * 9), (DC[0] + DN[0] * 8, DC[1] + DN[1] * 8, DC[2] + DN[2] * 8), 37, "black_gloss"),
    disc((DC[0] + DN[0] * 8.3, DC[1] + DN[1] * 8.3, DC[2] + DN[2] * 8.3), 33, DN, (0, 0.5, 0.866), "screen", "screen"),
 ]),
 dict(name="SteamLid", explode=(0, 0, 300), order=14, heavy=0.3, prims=[
    cyl((ST[0], ST[1], 318), (ST[0], ST[1], 326), 52.5, "white"),
    rbox((ST[0] + 50, ST[1] - 22, 320), (14, 12, 12), 3, "white"),
 ]),
 dict(name="SteamWand", explode=(45, -25, 345), order=15, heavy=0.35, prims=[
    *tube(WAND, 5.0, "chrome"),
    cyl((ST[0], ST[1] + 14, 326), (ST[0], ST[1] + 14, 334), 9, "chrome"),
    cyl((100, -76, 152), (100, -76, 108), 8.5, "chrome"), cyl((100, -76, 108), (100, -76, 99), 5.5, "chrome"),
 ]),
 dict(name="Hopper", explode=(0, 0, 335), order=16, heavy=0.4, prims=[
    cyl((GR[0], GR[1], 252), (GR[0], GR[1], 256), 50, "black"),
    cyl((GR[0], GR[1], 256), (GR[0], GR[1], 334), 49, "clear"),
    cyl((GR[0], GR[1], 256.5), (GR[0], GR[1], 296), 45.5, "beans"),
 ]),
 dict(name="HopperLid", explode=(0, 0, 395), order=17, heavy=0.2, prims=[
    cyl((GR[0], GR[1], 334), (GR[0], GR[1], 343), 50.5, "black"),
 ]),
]

# name -> (base RGB, metallic, roughness, alpha)  -- used for 3dm / fallback
MATS = {
 "white": ((0.74, 0.74, 0.725), 0.0, 0.42, 1), "stainless": ((0.74, 0.74, 0.75), 1.0, 0.28, 1),
 "chrome": ((0.9, 0.9, 0.9), 1.0, 0.07, 1), "grate": ((0.7, 0.7, 0.71), 1.0, 0.3, 1),
 "dark_metal": ((0.05, 0.05, 0.055), 1.0, 0.45, 1), "black": ((0.015, 0.015, 0.016), 0.0, 0.35, 1),
 "black_gloss": ((0.01, 0.01, 0.01), 0.0, 0.06, 1), "rubber": ((0.02, 0.02, 0.02), 0.0, 0.8, 1),
 "walnut": ((0.17, 0.075, 0.03), 0.0, 0.45, 1), "clear": ((0.6, 0.6, 0.6), 0.0, 0.04, 0.2),
 "ribbed_clear": ((0.6, 0.6, 0.6), 0.0, 0.08, 0.22), "scale_top": ((0.03, 0.03, 0.03), 0.6, 0.4, 1),
 "brass": ((0.78, 0.57, 0.22), 1.0, 0.3, 1), "copper": ((0.85, 0.45, 0.28), 1.0, 0.25, 1),
 "boiler": ((0.72, 0.72, 0.73), 1.0, 0.2, 1), "motor": ((0.03, 0.03, 0.035), 0.6, 0.4, 1),
 "beans": ((0.09, 0.04, 0.02), 0.0, 0.6, 1), "led": ((0.9, 0.9, 0.9), 0.0, 0.3, 1),
 "screen": ((0.0, 0.0, 0.0), 0.0, 0.1, 1),
}
FPS = 30
FRAMES = 600
