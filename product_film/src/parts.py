"""Parametric part definitions for the Meraki espresso machine (units: mm).
Axes: +X right, -Y front (toward user), +Z up.  Origin: centre of footprint on the table.
Overall envelope 370 x 370 x 415 mm (official spec); everything else is estimated."""

def rbox(c, s, r=0.0, mat="white"):      # box, vertical edges rounded with radius r
    return dict(t="rbox", c=c, s=s, r=r, mat=mat)
def cyl(p0, p1, r, mat="stainless"):     # cylinder between two points
    return dict(t="cyl", p0=p0, p1=p1, r=r, mat=mat)
def sph(c, r, mat="chrome"):
    return dict(t="sph", c=c, r=r, mat=mat)
def decal(c, w, h, img, mat):            # flat textured quad facing -Y (front)
    return dict(t="decal", c=c, w=w, h=h, img=img, mat=mat)
def disc(c, r, img, mat):                # textured disc facing -Y
    return dict(t="disc", c=c, r=r, img=img, mat=mat)

TX = 125.0          # tower x offset
PF = (0.0, -55.0)   # group head axis (x, y)

PARTS = [
 dict(name="Chassis", explode=(0, 0, 0), order=0, heavy=1.0, prims=[
    rbox((0, 0, 4), (370, 370, 8), 28, "dark_metal"),
    rbox((0, 92.5, 32), (370, 185, 48), 28, "white"),
    cyl((-150, -150, -6), (-150, -150, 0), 14, "rubber"), cyl((150, -150, -6), (150, -150, 0), 14, "rubber"),
    cyl((-150, 150, -6), (-150, 150, 0), 14, "rubber"),  cyl((150, 150, -6), (150, 150, 0), 14, "rubber"),
 ]),
 dict(name="DripTray", explode=(0, -170, 0), order=1, heavy=0.7, prims=[
    rbox((0, -93, 32), (370, 184, 48), 28, "white"),
    decal((0, -185.25, 32), 78, 13, "logo", "logo"),
 ]),
 dict(name="DripGrate", explode=(0, -170, 30), order=2, heavy=0.4, prims=[
    rbox((0, -93, 57.5), (352, 166, 3), 20, "grate"),
 ]),
 dict(name="ScalePlates", explode=(0, -170, 55), order=3, heavy=0.25, prims=[
    rbox((-TX, -72, 60.5), (98, 98, 3), 14, "stainless"),
    rbox((0, -72, 60.5), (104, 104, 3), 14, "stainless"),
 ]),
 dict(name="Portafilter", explode=(0, -90, 40), order=4, heavy=0.5, prims=[
    cyl((PF[0], PF[1], 152), (PF[0], PF[1], 182), 35, "stainless"),
    rbox((PF[0], PF[1], 145), (34, 22, 14), 6, "stainless"),
    cyl((-9, PF[1], 128), (-9, PF[1], 139), 4.5, "stainless"), cyl((9, PF[1], 128), (9, PF[1], 139), 4.5, "stainless"),
    cyl((0, -86, 168), (0, -108, 165), 9, "chrome"),
    cyl((0, -108, 165), (0, -212, 151), 12.5, "walnut"),
    cyl((0, -212, 151), (0, -216, 150.5), 12.5, "chrome"),
 ]),
 dict(name="Frame", explode=(0, 0, 110), order=5, heavy=0.8, prims=[
    rbox((0, 10, 205), (316, 4, 290), 0, "dark_metal"),
    rbox((-TX, -50, 209), (98, 104, 4), 16, "dark_metal"),
    rbox((0, -52, 209), (108, 108, 4), 16, "dark_metal"),
    rbox((TX, -50, 209), (98, 104, 4), 16, "dark_metal"),
 ]),
 dict(name="BrewBoiler_Group", explode=(0, 0, 110), order=6, heavy=0.8, prims=[
    cyl((PF[0], PF[1], 182.5), (PF[0], PF[1], 207), 38, "stainless"),
    cyl((PF[0], PF[1], 213), (PF[0], PF[1], 305), 36, "boiler"),
    cyl((PF[0], PF[1], 305), (PF[0], PF[1], 311), 30, "brass"),
    cyl((14, PF[1], 311), (14, PF[1], 326), 5, "brass"),
    cyl((14, PF[1], 326), (14, 6, 326), 3, "copper"), sph((14, PF[1], 326), 3, "copper"),
 ]),
 dict(name="Grinder", explode=(0, 0, 110), order=6.5, heavy=0.7, prims=[
    cyl((-TX, -55, 181), (-TX, -55, 207), 17, "black"),
    cyl((-TX, -50, 213), (-TX, -50, 292), 33, "motor"),
    cyl((-TX, -50, 292), (-TX, -50, 300), 26, "dark_metal"),
    cyl((-TX, -50, 300), (-TX, -50, 322), 24, "brass"),
    cyl((-TX, -50, 322), (-TX, -50, 340), 19, "stainless"),
 ]),
 dict(name="SteamBoiler_Pump", explode=(0, 0, 110), order=7, heavy=0.8, prims=[
    cyl((TX, 66, 90), (TX, 66, 200), 42, "boiler"),
    cyl((TX, 66, 200), (TX, 66, 207), 34, "brass"),
    cyl((TX - 14, 66, 207), (TX - 14, 66, 228), 5, "brass"),
    cyl((TX, 40, 228), (TX, -50, 228), 3, "copper"), cyl((TX - 14, 66, 228), (TX, 40, 228), 3, "copper"),
    sph((TX, 40, 228), 3, "copper"), sph((TX - 14, 66, 228), 3, "copper"),
    cyl((-150, 66, 95), (-70, 66, 95), 22, "black"),
    cyl((-70, 66, 95), (-40, 66, 95), 14, "brass"),
    rbox((0, 16, 300), (86, 3, 86), 0, "pcb"),
 ]),
 dict(name="SteamWand", explode=(115, -30, 200), order=8, heavy=0.3, prims=[
    sph((TX, -72, 199), 10, "chrome"),
    cyl((TX, -72, 199), (TX + 16, -96, 128), 4.5, "chrome"),
    sph((TX + 16, -96, 128), 4.5, "chrome"),
    cyl((TX + 16, -96, 128), (TX + 16, -99, 84), 4.5, "chrome"),
    cyl((TX + 16, -99, 84), (TX + 16, -99.6, 74), 5.8, "chrome"),
    cyl((TX + 11.5, -89.2, 148), (TX + 14.6, -93.9, 134), 6.5, "rubber"),
 ]),
 dict(name="WaterTank", explode=(0, 170, 60), order=9, heavy=0.6, prims=[
    rbox((0, 157, 196), (330, 52, 272), 22, "smoked"),
    rbox((0, 157, 335), (334, 56, 8), 24, "black"),
 ]),
 dict(name="Housing", explode=(0, 0, 330), order=10, heavy=1.0, prims=[
    rbox((0, 67.5, 208), (370, 125, 304), 28, "white"),
    rbox((-TX, -50, 282.5), (110, 120, 155), 22, "white"),
    rbox((0, -52, 282.5), (120, 124, 155), 22, "white"),
    rbox((TX, -50, 282.5), (110, 120, 155), 22, "white"),
 ]),
 dict(name="Display", explode=(0, -95, 330), order=11, heavy=0.3, prims=[
    cyl((0, -113.5, 300), (0, -118, 300), 37, "black_gloss"),
    disc((0, -118.2, 300), 31.5, "screen", "screen"),
 ]),
 dict(name="Knobs", explode=(0, -70, 330), order=11.5, heavy=0.25, prims=[
    cyl((-TX, -109.5, 300), (-TX, -113, 300), 25, "stainless"),
    cyl((-TX, -113, 300), (-TX, -128, 300), 22, "walnut"),
    cyl((-TX, -128, 300), (-TX, -130, 300), 15, "stainless"),
    cyl((TX, -109.5, 300), (TX, -113, 300), 25, "stainless"),
    cyl((TX, -113, 300), (TX, -128, 300), 22, "walnut"),
    cyl((TX, -128, 300), (TX, -130, 300), 15, "stainless"),
 ]),
 dict(name="CupTray", explode=(0, 0, 400), order=12, heavy=0.4, prims=[
    rbox((40, 67, 361.5), (250, 100, 3), 16, "grate"),
 ]),
 dict(name="Hopper", explode=(0, 0, 400), order=13, heavy=0.4, prims=[
    cyl((-TX, -50, 360), (-TX, -50, 364), 49, "black"),
    cyl((-TX, -50, 364), (-TX, -50, 408), 46, "smoked"),
    cyl((-TX, -50, 364.5), (-TX, -50, 386), 42, "beans"),
 ]),
 dict(name="HopperLid", explode=(0, 0, 455), order=14, heavy=0.2, prims=[
    cyl((-TX, -50, 408), (-TX, -50, 413), 47.5, "black"),
    cyl((-TX, -50, 413), (-TX, -50, 415), 14, "walnut"),
 ]),
]

# name -> (base RGB, metallic, roughness, alpha)  -- used for 3dm / fallback
MATS = {
 "white": ((0.86, 0.86, 0.84), 0.0, 0.42, 1), "stainless": ((0.74, 0.74, 0.75), 1.0, 0.28, 1),
 "chrome": ((0.9, 0.9, 0.9), 1.0, 0.07, 1), "grate": ((0.7, 0.7, 0.71), 1.0, 0.3, 1),
 "dark_metal": ((0.05, 0.05, 0.055), 1.0, 0.45, 1), "black": ((0.015, 0.015, 0.016), 0.0, 0.35, 1),
 "black_gloss": ((0.01, 0.01, 0.01), 0.0, 0.06, 1), "rubber": ((0.02, 0.02, 0.02), 0.0, 0.8, 1),
 "walnut": ((0.23, 0.11, 0.05), 0.0, 0.45, 1), "smoked": ((0.05, 0.045, 0.04), 0.0, 0.04, 0.38),
 "brass": ((0.78, 0.57, 0.22), 1.0, 0.3, 1), "copper": ((0.85, 0.45, 0.28), 1.0, 0.25, 1),
 "boiler": ((0.72, 0.72, 0.73), 1.0, 0.2, 1), "motor": ((0.03, 0.03, 0.035), 0.6, 0.4, 1),
 "pcb": ((0.02, 0.12, 0.06), 0.0, 0.5, 1), "beans": ((0.09, 0.04, 0.02), 0.0, 0.6, 1),
 "logo": ((0.2, 0.2, 0.2), 0.0, 0.4, 1), "screen": ((0.0, 0.0, 0.0), 0.0, 0.1, 1),
}
FPS = 30
FRAMES = 600
