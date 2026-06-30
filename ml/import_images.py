import argparse
import shutil
from pathlib import Path

CLASSES = {
    "herpes_genital",
    "sifilis_lesion",
    "vph_verrugas",
    "otra_infeccion",
    "no_relacionado",
    "imagen_no_apta",
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Importa imagenes autorizadas a ml/data/raw/<clase>."
    )
    parser.add_argument("source", type=Path, help="Carpeta con imagenes a importar.")
    parser.add_argument(
        "target_class",
        choices=sorted(CLASSES),
        help="Clase a la que pertenecen las imagenes.",
    )
    parser.add_argument("--raw-dir", default=Path("data/raw"), type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.source.exists():
        raise SystemExit(f"No existe la carpeta: {args.source}")
    target = args.raw_dir / args.target_class
    target.mkdir(parents=True, exist_ok=True)

    copied = 0
    for image in args.source.rglob("*"):
        if not image.is_file() or image.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        output = unique_path(target / image.name)
        shutil.copy2(image, output)
        copied += 1

    print(f"Imagenes importadas a {target}: {copied}")


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    counter = 1
    while True:
        candidate = path.with_name(f"{stem}_{counter}{suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


if __name__ == "__main__":
    main()
