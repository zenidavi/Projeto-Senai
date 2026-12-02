"""Regiao de interesse da Estacao 3, sem acesso a Serial ou comandos de movimento."""
import json
import math
import os
from pathlib import Path
from uuid import uuid4


def caminho_roi():
    import config as cfg
    return cfg.ROOT_DIR / "roi_estacao3.json"


def validar(d):
    if not isinstance(d, dict):
        raise ValueError("ROI invalida.")
    chaves = ("x", "y", "w", "h", "aspecto")
    if any(type(d.get(k)) not in (int, float) for k in chaves):
        raise ValueError("Coordenadas numericas obrigatorias.")
    x,y,w,h,a = (float(d[k]) for k in chaves)
    if not all(math.isfinite(v) for v in (x,y,w,h,a)):
        raise ValueError("Coordenadas invalidas.")
    if not (0 <= x < 1 and 0 <= y < 1 and w >= .08 and h >= .08
            and x+w <= 1.00000001 and y+h <= 1.00000001 and .2 <= a <= 6):
        raise ValueError("Selecione uma regiao de pelo menos 8% por eixo, dentro da imagem.")
    if type(d.get("camera")) is not int or d["camera"] < 0:
        raise ValueError("Indice de camera invalido.")
    return dict(x=x,y=y,w=min(w,1-x),h=min(h,1-y),aspecto=a,camera=d["camera"])


def carregar(path=None):
    p=Path(path) if path is not None else caminho_roi()
    if not p.exists():
        return None
    return validar(json.loads(p.read_text(encoding="utf-8")))


def salvar(d,path=None):
    d=validar(d)
    p=Path(path) if path is not None else caminho_roi()
    tmp=p.with_name("."+p.name+"."+uuid4().hex+".tmp")
    try:
        tmp.write_text(json.dumps(d,indent=2),encoding="utf-8")
        os.replace(tmp,p)
    finally:
        tmp.unlink(missing_ok=True)
    return d


def limites(roi, largura, altura, camera):
    if roi["camera"] != camera or abs((largura/altura)/roi["aspecto"]-1) > .02:
        raise RuntimeError("Camera ou proporcao mudou. Recalibre a ROI com Serial desligada.")
    return (roi["x"]*largura,roi["y"]*altura,
            (roi["x"]+roi["w"])*largura,(roi["y"]+roi["h"])*altura)


def situar(box, area):
    """Aceita centro interno e >=80% da caixa dentro da ROI.
    Caixa parcialmente na borda e ambigua, nunca equivale a vazio.
    """
    x1,y1,x2,y2 = map(float,box)
    l,t,r,b = area
    if not all(math.isfinite(v) for v in (x1,y1,x2,y2)) or x2<=x1 or y2<=y1:
        return "BORDA"
    inter=max(0,min(x2,r)-max(x1,l))*max(0,min(y2,b)-max(y1,t))
    if inter <= 0:
        return "FORA"
    cx,cy=(x1+x2)/2,(y1+y2)/2
    if l<=cx<=r and t<=cy<=b and inter/((x2-x1)*(y2-y1))>=.8:
        return "DENTRO"
    return "BORDA"
