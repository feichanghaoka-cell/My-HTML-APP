"""Render frames from Product_Animation.blend.
Usage: python3 render.py <blend> <out_dir> <start> <end> <step> <res_percent> <samples> [threads]"""
import sys, os, time, bpy
blend, out, s, e, step, pct, spp = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:8])
threads = int(sys.argv[8]) if len(sys.argv) > 8 else 0
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; sc.render.resolution_percentage = pct; sc.cycles.samples = spp
if threads: sc.render.threads_mode = "FIXED"; sc.render.threads = threads
os.makedirs(out, exist_ok=True)
for f in range(s, e + 1, step):
    p = os.path.join(out, "f%04d.png" % f)
    if os.path.exists(p): continue
    open(p, "wb").close()          # claim (lets several workers share one range)
    t = time.time(); sc.frame_set(f); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print("frame %d %.1fs" % (f, time.time() - t), flush=True)
