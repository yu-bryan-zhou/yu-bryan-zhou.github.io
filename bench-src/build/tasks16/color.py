import cv2, json, numpy as np, glob                 # the submission's own colour grade: fit a plain render to its delivered video at the same view
f = 4165; a = cv2.resize(cv2.cvtColor(cv2.imread(f"nv0/{f:05d}.png"), cv2.COLOR_BGR2RGB), (270, 480), interpolation=cv2.INTER_AREA) / 255.; b = cv2.resize(cv2.cvtColor(cv2.imread(f"rgb/{f:05d}.jpg"), cv2.COLOR_BGR2RGB), (270, 480), interpolation=cv2.INTER_AREA) / 255.
A = np.c_[a.reshape(-1, 3), a.reshape(-1, 3) ** 2, np.ones(270 * 480)]; B = b.reshape(-1, 3); w = np.ones(len(A), bool)
for _ in range(4): M = np.linalg.lstsq(A[w], B[w], rcond=None)[0]; e = np.abs(A @ M - B).max(1); w = e < np.percentile(e, 85)
json.dump(M.tolist(), open("nv_color.json", "w")); print("median error", round(float(np.median(e)), 3))
