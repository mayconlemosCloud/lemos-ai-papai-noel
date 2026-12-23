"""MediaPipe Face Landmarker v1. https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker/python"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
LIB=Path(__file__).resolve().parent/'face_lib'

def detect(img):
    """Return 478 xy coordinates, original pixels. Raise ValueError if no face."""
    if str(LIB) not in sys.path:
        sys.path.insert(0,str(LIB))
    import mediapipe as mp
    v=mp.tasks.vision
    opts=v.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(
        model_asset_buffer=(LIB/'face_landmarker.task').read_bytes()),
        min_face_detection_confidence=.36,min_face_presence_confidence=.36)
    img=img.convert('RGB')
    W,H=img.size
    with v.FaceLandmarker.create_from_options(opts) as model:
        for side in [max(W,H), int(H*.65), int(H*.38), int(H*.25)]:
            # Prioritize upper middle, then overlapping columns, left and right.
            w,h=min(side,W),min(side,H)
            for y in sorted(set([0,min(int(.14*H),H-h),min(int(.31*H),H-h)])):
                for x in sorted(set(round(i*(W-w)/max(1,round(2*(W-w)/w))) for i in range(max(1,round(2*(W-w)/w))+1)),key=lambda x:abs(x-(W-w)/2)):
                    crop=np.asarray(img.crop((x,y,x+w,y+h))).copy()
                    out=model.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=crop))
                    if out.face_landmarks:
                        points=np.array([(x+p.x*w,y+p.y*h) for p in out.face_landmarks[0]],dtype=np.float32)
                        if np.linalg.norm(points[33]-points[263])>12:
                            return points
    raise ValueError('Rosto não localizado. Tente um recorte mais próximo.')
if __name__=='__main__':
    pts=detect(Image.open(sys.argv[1]))
    print('Pontos:',pts.shape,'caixa:',pts.min(0),pts.max(0))
    for i in [33,263,1,61,291,13,14]:
        print(i,pts[i])
