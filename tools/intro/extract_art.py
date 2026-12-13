import numpy as np, cv2
from PIL import Image
ids=['19086d63','d37fe671','d6ff1b74','ae4accab','7a9e2c58']
BG=np.array([251,251,249],np.uint8)
X0,Y0,X1,Y1=470,30,900,410
erase={0:[(470,330,660,410),(470,60,515,200)],1:[(470,60,515,200),(470,322,565,362),(470,365,660,410)],2:[(470,282,525,318),(470,60,515,200)],3:[(470,278,595,318),(470,60,505,200)],4:[(470,285,505,318)]}
src=[np.array(Image.open(f'/mnt/user-data/uploads/{f}-image.jpg').convert('RGB')) for f in ids]
# 깨끗한 성경책: 5번 그림에서, 사람 아이콘(오른쪽 위)을 빼고 바깥 배경을 채워 실루엣을 얻는다
b5=src[4].copy()
bx0,by0,bx1,by1=548,180,840,400
crop=b5[by0:by1,bx0:bx1].copy()
dark=(np.abs(crop.astype(int)-BG.astype(int)).sum(2)>40).astype(np.uint8)
# 아이콘 영역 지우기
dark[:max(0,218-by0),max(0,688-bx0):]=0
dark=cv2.morphologyEx(dark,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
ff=(1-dark).astype(np.uint8)*255
h,w=ff.shape;m=np.zeros((h+2,w+2),np.uint8)
cv2.floodFill(ff,m,(0,0),128)
sil=(ff!=128).astype(np.uint8)
sil=cv2.morphologyEx(sil,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
n,lab,st,_=cv2.connectedComponentsWithStats(sil)
k=1+np.argmax(st[1:,cv2.CC_STAT_AREA]);sil=(lab==k).astype(np.uint8)
sil=cv2.dilate(sil,np.ones((3,3),np.uint8))
print('silhouette area',sil.sum())
for i,a in enumerate(src):
    im=a[Y0:Y1,X0:X1].copy()
    for (x0,y0,x1,y1) in erase[i]:
        im[y0-Y0:y1-Y0,x0-X0:x1-X0]=BG
    # 성경책 붙이기
    reg=im[by0-Y0:by1-Y0,bx0-X0:bx1-X0]
    reg[sil==1]=crop[sil==1]
    # 배경을 투명하게 (밝기 기반 알파)
    g=im.astype(float);d=np.clip((BG.astype(float)-g).max(2)/60,0,1)
    alpha=(d*255).astype(np.uint8)
    # 성경책 안쪽(흰 종이)은 불투명
    al=alpha.copy();sub=al[by0-Y0:by1-Y0,bx0-X0:bx1-X0];sub[sil==1]=255
    out=np.dstack([im,al])
    Image.fromarray(out,'RGBA').save(f'illu{i+1}.png')
# 로고
logo=src[0][0:75,30:460];Image.fromarray(logo).save('logo.png')
