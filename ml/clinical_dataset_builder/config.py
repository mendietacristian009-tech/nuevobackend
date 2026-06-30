from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATASET_DIR = PROJECT_ROOT / "dataset"
METADATA_CSV = PROJECT_ROOT / "metadata.csv"
REJECTED_CSV = PROJECT_ROOT / "rejected_images.csv"
CURATED_SOURCES_CSV = PROJECT_ROOT / "approved_sources.csv"

MAX_IMAGES_PER_CATEGORY = 20
OUTPUT_SIZE = 512
MIN_WIDTH = 220
MIN_HEIGHT = 220
MIN_CONTRAST = 8.0
REQUEST_TIMEOUT = 25
REQUEST_DELAY_SECONDS = 1.0
USER_AGENT = (
    "SaludSexualBoliviaAcademicDataset/0.1 "
    "(educational non-diagnostic project; contact: local-academic-use)"
)

ACCEPTED_LICENSE_TOKENS = (
    "cc0",
    "public domain",
    "pd",
    "cc-by",
    "cc by",
    "cc-by-sa",
    "cc by-sa",
    "creative commons attribution",
)

BLOCKED_DOMAINS = (
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "telegram.org",
    "whatsapp.com",
    "reddit.com",
    "x.com",
    "twitter.com",
    "porn",
    "xvideos",
    "xnxx",
)

IDENTIFIABLE_TERMS = (
    "face",
    "portrait",
    "selfie",
    "child",
    "children",
    "minor",
    "pediatric",
    "paediatric",
    "baby",
    "infant",
    "neonate",
    "tattoo",
    "name",
    "passport",
    "identity card",
)

CATEGORIES = {
    "mujeres": {
        "chancroide": ["chancroid", "haemophilus ducreyi", "chancroide ulcer"],
        "clamidia": ["chlamydia", "chlamydia trachomatis"],
        "donovanosis": ["donovanosis", "granuloma inguinale"],
        "epi": ["pelvic inflammatory disease", "enfermedad pelvica inflamatoria"],
        "gonorrea": ["gonorrhea", "neisseria gonorrhoeae"],
        "hepatitis_b_c": ["hepatitis b", "hepatitis c", "viral hepatitis"],
        "herpes_genital": ["genital herpes", "hsv-2", "herpes simplex genital"],
        "lgv": ["lymphogranuloma venereum", "lgv"],
        "candidiasis_vaginal": ["vaginal candidiasis", "candida infection"],
        "molusco_contagioso": ["molluscum contagiosum"],
        "pediculosis_pubica": ["pubic lice", "pediculosis pubis"],
        "sarna": ["scabies", "escabiosis"],
        "sifilis": ["syphilis", "treponema pallidum"],
        "tricomoniasis": ["trichomoniasis", "trichomonas vaginalis"],
        "vaginosis_bacteriana": ["bacterial vaginosis"],
        "vih_sida": ["hiv", "aids", "opportunistic infections"],
        "vph_verrugas": ["hpv", "genital warts", "condyloma acuminata"],
    },
    "varones": {
        "balanitis_candida": ["balanitis", "candida balanitis"],
        "chancroide": ["chancroid", "haemophilus ducreyi", "chancroide ulcer"],
        "clamidia": ["chlamydia", "chlamydia trachomatis"],
        "donovanosis": ["donovanosis", "granuloma inguinale"],
        "gonorrea": ["gonorrhea", "neisseria gonorrhoeae"],
        "hepatitis_b_c": ["hepatitis b", "hepatitis c", "viral hepatitis"],
        "herpes_genital": ["genital herpes", "hsv-2", "herpes simplex genital"],
        "lgv": ["lymphogranuloma venereum", "lgv"],
        "molusco_contagioso": ["molluscum contagiosum"],
        "pediculosis_pubica": ["pubic lice", "pediculosis pubis"],
        "sarna": ["scabies", "escabiosis"],
        "sifilis": ["syphilis", "treponema pallidum"],
        "vih_sida": ["hiv", "aids", "opportunistic infections"],
        "vph_verrugas": ["hpv", "genital warts", "condyloma acuminata"],
    },
}

METADATA_COLUMNS = [
    "sexo",
    "categoria",
    "nombre_archivo",
    "fuente_url",
    "pagina_origen",
    "licencia",
    "autor_o_institucion",
    "fecha_descarga",
    "ancho_original",
    "alto_original",
    "formato_original",
    "hash_archivo",
    "hash_perceptual",
    "estado_validacion",
    "observaciones",
]

REJECTED_COLUMNS = [
    "sexo",
    "categoria",
    "fuente_url",
    "pagina_origen",
    "motivo",
    "observaciones",
]
