from __future__ import annotations

import argparse
import csv
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from tqdm import tqdm

from config import (
    CATEGORIES,
    DATASET_DIR,
    MAX_IMAGES_PER_CATEGORY,
    METADATA_COLUMNS,
    METADATA_CSV,
    REJECTED_COLUMNS,
    REJECTED_CSV,
)
from sources import (
    allowed_by_license,
    blocked_by_domain,
    build_session,
    context_has_identifiable_terms,
    default_sources,
    robots_allowed,
)
from utils_image import (
    ImageValidationError,
    download_bytes,
    file_safe_name,
    validate_and_process_image,
)


def main() -> None:
    args = parse_args()
    create_structure()
    metadata_rows = read_existing_rows(METADATA_CSV)
    rejected_rows = read_existing_rows(REJECTED_CSV)
    known_hashes: set[str] = {
        str(row.get("hash_archivo", "")) for row in metadata_rows if row.get("hash_archivo")
    }
    known_phashes: set[str] = {
        str(row.get("hash_perceptual", ""))
        for row in metadata_rows
        if row.get("hash_perceptual")
    }
    session = build_session()
    sources = default_sources()

    max_images = args.max
    selected = selected_categories(args.sexo, args.categoria)

    try:
        for sexo, categories in selected.items():
            for categoria, keywords in categories.items():
                accepted = 0
                progress = tqdm(
                    total=max_images,
                    desc=f"{sexo}/{categoria}",
                    unit="img",
                )
                for source in sources:
                    if accepted >= max_images:
                        break
                    for candidate in source.search(keywords, max_images * 3):
                        if accepted >= max_images:
                            break
                        result = validate_candidate(candidate, session, keywords)
                        if result:
                            rejected_rows.append(rejected_row(sexo, categoria, candidate, result))
                            continue
                        try:
                            content = download_bytes(session, candidate.image_url)
                            output_name = f"{accepted + 1:02d}_{file_safe_name(candidate.title)}.jpg"
                            output_path = DATASET_DIR / sexo / categoria / output_name
                            image_info = validate_and_process_image(content, output_path)
                            if image_info["hash_archivo"] in known_hashes:
                                output_path.unlink(missing_ok=True)
                                rejected_rows.append(
                                    rejected_row(sexo, categoria, candidate, "imagen duplicada")
                                )
                                continue
                            if image_info["hash_perceptual"] in known_phashes:
                                output_path.unlink(missing_ok=True)
                                rejected_rows.append(
                                    rejected_row(sexo, categoria, candidate, "imagen duplicada")
                                )
                                continue
                            known_hashes.add(str(image_info["hash_archivo"]))
                            known_phashes.add(str(image_info["hash_perceptual"]))
                            metadata_rows.append(
                                {
                                    "sexo": sexo,
                                    "categoria": categoria,
                                    "nombre_archivo": str(output_path.relative_to(DATASET_DIR)),
                                    "fuente_url": candidate.image_url,
                                    "pagina_origen": candidate.page_url,
                                    "licencia": candidate.license,
                                    "autor_o_institucion": candidate.author,
                                    "fecha_descarga": datetime.now(timezone.utc).isoformat(),
                                    "ancho_original": image_info["ancho_original"],
                                    "alto_original": image_info["alto_original"],
                                    "formato_original": image_info["formato_original"],
                                    "hash_archivo": image_info["hash_archivo"],
                                    "hash_perceptual": image_info["hash_perceptual"],
                                    "estado_validacion": "licencia_clara_validacion_automatica",
                                    "observaciones": (
                                        f"fuente={candidate.source_name}; revisar manualmente antes de entrenar"
                                    ),
                                }
                            )
                            accepted += 1
                            progress.update(1)
                        except ImageValidationError as exc:
                            rejected_rows.append(
                                rejected_row(sexo, categoria, candidate, str(exc))
                            )
                        except Exception as exc:
                            rejected_rows.append(
                                rejected_row(sexo, categoria, candidate, "error de descarga", str(exc))
                            )
                        time.sleep(0.5)
                progress.close()
    finally:
        write_csv(METADATA_CSV, METADATA_COLUMNS, metadata_rows)
        write_csv(REJECTED_CSV, REJECTED_COLUMNS, rejected_rows)
        print(f"Metadata: {METADATA_CSV}")
        print(f"Rechazos: {REJECTED_CSV}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Descarga dataset educativo de imagenes clinicas con licencias claras."
    )
    parser.add_argument("--max", type=int, default=MAX_IMAGES_PER_CATEGORY)
    parser.add_argument("--sexo", choices=["mujeres", "varones"])
    parser.add_argument("--categoria")
    return parser.parse_args()


def selected_categories(sexo: str | None, categoria: str | None):
    selected = CATEGORIES
    if sexo:
        selected = {sexo: CATEGORIES[sexo]}
    if categoria:
        filtered = {}
        for sex_key, categories in selected.items():
            if categoria in categories:
                filtered[sex_key] = {categoria: categories[categoria]}
        if not filtered:
            raise SystemExit(f"Categoria no encontrada: {categoria}")
        selected = filtered
    return selected


def create_structure() -> None:
    for sexo, categories in CATEGORIES.items():
        for categoria in categories:
            (DATASET_DIR / sexo / categoria).mkdir(parents=True, exist_ok=True)


def validate_candidate(candidate, session, keywords: list[str]) -> str | None:
    if not candidate.image_url or not candidate.page_url:
        return "sin licencia clara"
    if blocked_by_domain(candidate.image_url) or blocked_by_domain(candidate.page_url):
        return "fuente no confiable"
    if not allowed_by_license(candidate.license):
        return "sin licencia clara"
    if context_has_identifiable_terms(
        candidate.title, candidate.context_text, candidate.image_url, candidate.page_url
    ):
        return "posible dato identificable"
    searchable_text = " ".join(
        [candidate.title, candidate.context_text, candidate.image_url, candidate.page_url]
    ).lower()
    if not any(keyword.lower() in searchable_text for keyword in keywords):
        return "categoria no relacionada"
    if not robots_allowed(session, candidate.image_url):
        return "fuente no confiable"
    return None


def rejected_row(sexo: str, categoria: str, candidate, motivo: str, extra: str = ""):
    return {
        "sexo": sexo,
        "categoria": categoria,
        "fuente_url": getattr(candidate, "image_url", ""),
        "pagina_origen": getattr(candidate, "page_url", ""),
        "motivo": motivo,
        "observaciones": extra or getattr(candidate, "title", ""),
    }


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False, encoding="utf-8")


def read_existing_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return pd.read_csv(path).fillna("").to_dict("records")


if __name__ == "__main__":
    main()
