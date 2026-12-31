import cv2,numpy as np,json,glob
from concurrent.futures import ThreadPoolExecutor
F=[cv2.imread(f'build/fr/{i:03d}.jpg') for i in range(1,104)]
hsv=[cv2.cvtColor(f,cv2.COLOR_BGR2HSV) for f in F[::6]]
m=np.mean([cv2.inRange(h,(50,170,130),(70,255,255))>0 for h in hsv],0)>.6
m=cv2.dilate(m.astype(np.uint8)*255,np.ones((13,13),np.uint8))
print('mask px',(m>0).mean())
G=list(ThreadPoolExecutor(4).map(lambda f:cv2.inpaint(f,m,7,cv2.INPAINT_TELEA),F))
for i,g in enumerate(G):cv2.imwrite(f'build2/fr/{i+1:03d}.jpg',g,[1,95])
bg=np.median(np.stack([cv2.resize(g,(270,480)) for g in G[:80]]),0).astype(np.uint8)
T=[]
for i,g in enumerate(G):
    d=cv2.absdiff(cv2.resize(g,(270,480)),bg).max(2)>45
    n,l,s,c=cv2.connectedComponentsWithStats(d.astype(np.uint8))
    best=None
    for k in range(1,n):
        x,y,w,h,a=s[k]
        if a>=12 and 80<x+w/2<190 and (T==[] or T[-1] is None or abs(y+h/2-(T[-1][1])/4)<60+w): 
            if best is None or (y<best[1] if i<85 else a>best[4]): best=(x,y,w,h,a)
    T.append(None if best is None else [round(float(v)*4) for v in (best[0]+best[2]/2,best[1]+best[3]/2,best[2],best[3])])
json.dump(T,open('track.json','w'))
for i in range(0,103,6):print(i,T[i])
print(T[92:])
cv2.imwrite('trk/s.jpg',np.hstack([cv2.resize(G[i],(360,640)) for i in(0,45,75,90,97)]))
