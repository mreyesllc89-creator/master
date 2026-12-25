"""The repeat (REPEAT.md): adds up the monthly sums of N and P over several draws of settings, so that sum_n.py and sum_p.py give the result of all draws together.
usage: pool_n.py <working folder of draw 1> <draw 2> ...   (writes res/n_*.npz into LOMA_IMPROVE)"""
import sys, os, glob, numpy as np
import core as K
D = sys.argv[1:]; assert all(os.path.realpath(d) != os.path.realpath(K.HERE) for d in D), "LOMA_IMPROVE has to be a folder of its own"; os.makedirs(f"{K.HERE}/res", exist_ok=True); names = sorted(os.path.basename(p) for p in glob.glob(f"{D[0]}/res/n_*_*_*.npz"))
for n in names:
    Z = [np.load(f"{d}/res/{n}") for d in D]; assert len({int(z["m0"]) for z in Z}) == 1 and len({z["A"].shape for z in Z}) == 1, n     # the same months in every draw
    np.savez_compressed(f"{K.HERE}/res/{n}", A=sum(z["A"] for z in Z), P=np.concatenate([z["P"] for z in Z], axis=1), m0=int(Z[0]["m0"]))
print(len(names), "files from", len(D), "draws")
