import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

RAW_DIR = Path("data/raw")
MODEL_DIR = Path("../backend/app/model")
MODEL_PATH = MODEL_DIR / "lightweight_image_model.json"
IMG_SIZE = (224, 224)
SEED = 42
CLASSES = [
    "herpes_genital",
    "sifilis_lesion",
    "vph_verrugas",
    "otra_infeccion",
    "no_relacionado",
    "imagen_no_apta",
]


def main() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    ensure_demo_negative_images()
    samples: dict[str, list[list[float]]] = {class_name: [] for class_name in CLASSES}
    for class_name in CLASSES:
        for image_path in (RAW_DIR / class_name).glob("*"):
            if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                continue
            try:
                features = extract_features(image_path)
            except Exception:
                continue
            samples[class_name].append(features)

    centroids = {}
    counts = {}
    for class_name, vectors in samples.items():
        counts[class_name] = len(vectors)
        if vectors:
            centroids[class_name] = np.mean(np.asarray(vectors), axis=0).tolist()

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.write_text(
        json.dumps(
            {
                "model_type": "nearest_centroid_demo",
                "image_size": IMG_SIZE,
                "classes": list(centroids.keys()),
                "centroids": centroids,
                "counts": counts,
                "threshold": 0.58,
                "note": (
                    "Modelo demo educativo. No diagnostico. Reemplazar por un "
                    "modelo clinico validado con dataset suficiente."
                ),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Modelo liviano guardado en {MODEL_PATH}")
    for class_name, count in counts.items():
        print(f"- {class_name}: {count} imagenes")


def ensure_demo_negative_images() -> None:
    create_no_relacionado()
    create_imagen_no_apta()


def create_no_relacionado() -> None:
    output_dir = RAW_DIR / "no_relacionado"
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.glob("demo_*.jpg")):
        return
    for index in range(40):
        img = Image.new("RGB", IMG_SIZE, random_color())
        draw = ImageDraw.Draw(img)
        for _ in range(random.randint(4, 12)):
            shape = random.choice(["rect", "ellipse", "line"])
            color = random_color()
            x1, y1 = random.randint(0, 223), random.randint(0, 223)
            x2, y2 = random.randint(0, 223), random.randint(0, 223)
            x_min, x_max = sorted_pair(x1, x2)
            y_min, y_max = sorted_pair(y1, y2)
            box = (x_min, y_min, x_max, y_max)
            if shape == "rect":
                draw.rectangle(box, fill=color)
            elif shape == "ellipse":
                draw.ellipse(box, fill=color)
            else:
                draw.line((x1, y1, x2, y2), fill=color, width=random.randint(2, 8))
        img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0, 1.2)))
        img.save(output_dir / f"demo_no_relacionado_{index:03d}.jpg", quality=90)


def create_imagen_no_apta() -> None:
    output_dir = RAW_DIR / "imagen_no_apta"
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.glob("demo_*.jpg")):
        return
    for index in range(40):
        mode = random.choice(["dark", "bright", "blur", "noise"])
        if mode == "dark":
            img = Image.new("RGB", IMG_SIZE, (random.randint(0, 25),) * 3)
        elif mode == "bright":
            img = Image.new("RGB", IMG_SIZE, (random.randint(235, 255),) * 3)
        elif mode == "noise":
            data = np.random.randint(0, 255, (*IMG_SIZE, 3), dtype=np.uint8)
            img = Image.fromarray(data, "RGB")
        else:
            img = Image.new("RGB", IMG_SIZE, random_color())
            draw = ImageDraw.Draw(img)
            for _ in range(10):
                draw.rectangle(
                    random_box(),
                    fill=random_color(),
                )
            img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(5, 12)))
        img.save(output_dir / f"demo_imagen_no_apta_{index:03d}.jpg", quality=85)


def extract_features(path: Path) -> list[float]:
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img).convert("RGB").resize(IMG_SIZE)
        array = np.asarray(img, dtype=np.float32) / 255.0
    gray = np.mean(array, axis=2)
    color_means = array.mean(axis=(0, 1))
    color_stds = array.std(axis=(0, 1))
    hist_features = []
    for channel in range(3):
        hist, _ = np.histogram(array[:, :, channel], bins=8, range=(0, 1), density=True)
        hist_features.extend(hist.tolist())
    gx = np.diff(gray, axis=1)
    gy = np.diff(gray, axis=0)
    edge_mean = float((np.abs(gx).mean() + np.abs(gy).mean()) / 2)
    edge_std = float((np.abs(gx).std() + np.abs(gy).std()) / 2)
    return [
        *color_means.tolist(),
        *color_stds.tolist(),
        *hist_features,
        float(gray.mean()),
        float(gray.std()),
        edge_mean,
        edge_std,
    ]


def random_color() -> tuple[int, int, int]:
    return (
        random.randint(30, 230),
        random.randint(30, 230),
        random.randint(30, 230),
    )


def sorted_pair(a: int, b: int) -> tuple[int, int]:
    return (min(a, b), max(a, b))


def random_box() -> tuple[int, int, int, int]:
    x1, x2 = sorted_pair(random.randint(0, 223), random.randint(0, 223))
    y1, y2 = sorted_pair(random.randint(0, 223), random.randint(0, 223))
    return x1, y1, x2, y2


if __name__ == "__main__":
    main()
