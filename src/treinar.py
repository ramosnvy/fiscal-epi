"""Treina o YOLOv8n (pré-treinado no COCO) no recorte de 5 classes do Construction-PPE."""
import argparse, shutil
from pathlib import Path
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--name", default="yolov8n_epi5")
    a = ap.parse_args()
    model = YOLO("yolov8n.pt")  # transfer learning a partir do COCO
    model.train(data=str(ROOT / "datasets/epi5/data.yaml"), epochs=a.epochs, imgsz=a.imgsz,
                batch=a.batch, patience=20, seed=42, deterministic=True, workers=4,
                project=str(ROOT / "runs"), name=a.name, exist_ok=True, plots=True)
    # copia os melhores pesos para modelo/best.pt (o caminho que escolher_limiar, avaliar e inferir usam)
    (ROOT / "modelo").mkdir(exist_ok=True)
    shutil.copy(ROOT / "runs" / a.name / "weights" / "best.pt", ROOT / "modelo" / "best.pt")
