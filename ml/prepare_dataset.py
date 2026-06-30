import argparse
import random
import shutil
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

CLASSES = [
    "herpes_genital",
    "sifilis_lesion",
    "vph_verrugas",
    "otra_infeccion",
    "no_relacionado",
    "imagen_no_apta",
]

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepara imagenes raw en train/val/test para entrenar la CNN."
    )
    parser.add_argument("--raw-dir", default="data/raw", type=Path)
    parser.add_argument("--out-dir", default="data/processed", type=Path)
    parser.add_argument("--val", default=0.15, type=float)
    parser.add_argument("--test", default=0.15, type=float)
    parser.add_argument("--seed", default=42, type=int)
    parser.add_argument("--image-size", default=224, type=int)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    random.seed(args.seed)
    create_raw_structure(args.raw_dir)

    if args.out_dir.exists():
      shutil.rmtree(args.out_dir)

    summary: dict[str, dict[str, int]] = {}
    for class_name in CLASSES:
        source_dir = args.raw_dir / class_name
        images = [
            path
            for path in source_dir.iterdir()
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ]
        random.shuffle(images)
        train_images, val_images, test_images = split_images(
            images, args.val, args.test
        )
        summary[class_name] = {
            "train": len(train_images),
            "val": len(val_images),
            "test": len(test_images),
        }
        write_split(train_images, args.out_dir / "train" / class_name, args.image_size)
        write_split(val_images, args.out_dir / "val" / class_name, args.image_size)
        write_split(test_images, args.out_dir / "test" / class_name, args.image_size)

    print("Dataset preparado:")
    for class_name, counts in summary.items():
        print(
            f"- {class_name}: train={counts['train']} val={counts['val']} test={counts['test']}"
        )
    warn_small_classes(summary)


def create_raw_structure(raw_dir: Path) -> None:
    for class_name in CLASSES:
        (raw_dir / class_name).mkdir(parents=True, exist_ok=True)


def split_images(
    images: list[Path], val_ratio: float, test_ratio: float
) -> tuple[list[Path], list[Path], list[Path]]:
    total = len(images)
    test_count = int(total * test_ratio)
    val_count = int(total * val_ratio)
    test_images = images[:test_count]
    val_images = images[test_count : test_count + val_count]
    train_images = images[test_count + val_count :]
    return train_images, val_images, test_images


def write_split(images: list[Path], output_dir: Path, image_size: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for index, source in enumerate(images):
        output = output_dir / f"{index:05d}_{source.stem}.jpg"
        try:
            with Image.open(source) as img:
                img = ImageOps.exif_transpose(img).convert("RGB")
                img.thumbnail((image_size, image_size))
                canvas = Image.new("RGB", (image_size, image_size), (0, 0, 0))
                left = (image_size - img.width) // 2
                top = (image_size - img.height) // 2
                canvas.paste(img, (left, top))
                canvas.save(output, "JPEG", quality=92, optimize=True)
        except (OSError, UnidentifiedImageError) as exc:
            print(f"Imagen omitida: {source} ({exc})")


def warn_small_classes(summary: dict[str, dict[str, int]]) -> None:
    for class_name, counts in summary.items():
        total = sum(counts.values())
        if total == 0:
            print(f"ADVERTENCIA: falta agregar imagenes en data/raw/{class_name}")
        elif total < 50:
            print(
                f"ADVERTENCIA: {class_name} tiene solo {total} imagenes. "
                "Para un prototipo serio intenta reunir al menos 100-200 por clase."
            )


if __name__ == "__main__":
    main()
