import json
from io import BytesIO
from pathlib import Path
from typing import List, Optional

import numpy as np
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageOps, ImageStat, UnidentifiedImageError
from pydantic import BaseModel, Field

try:
    import tensorflow as tf
except ImportError:
    tf = None

app = FastAPI(title="SaludSexual Bolivia API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=800)
    locale: str = "es-BO"


class ChatResponse(BaseModel):
    answer: str
    safety_notice: str
    suggested_actions: List[str]


class ImageResult(BaseModel):
    risk_level: str
    detected_condition: Optional[str] = None
    image_quality: str
    probabilities: dict[str, float]
    recommendations: List[str]
    medical_notice: str


class HealthCenter(BaseModel):
    id: str
    name: str
    address: str
    phone: str
    lat: float
    lng: float
    distance_km: Optional[float] = None
    rating: float
    services: List[str]
    free: bool
    lgbtiq_friendly: bool


CENTERS = [
    HealthCenter(
        id="maica",
        name="Centro de Salud Maica Central",
        address="Av. La Maica Central, Cochabamba",
        phone="+591 4 1234567",
        lat=-17.4203,
        lng=-66.1568,
        distance_km=1.2,
        rating=4.5,
        services=[
            "Pruebas de VIH/Sifilis",
            "Consulta ginecologica",
            "Pruebas de VPH",
            "Atencion confidencial",
        ],
        free=True,
        lgbtiq_friendly=True,
    ),
    HealthCenter(
        id="san-vicente",
        name="Centro de Salud San Vicente",
        address="Av. America, Bajo Aranjuez",
        phone="+591 4 7654321",
        lat=-17.3821,
        lng=-66.1614,
        distance_km=2.8,
        rating=4.2,
        services=["Pruebas ITS", "Consejeria"],
        free=True,
        lgbtiq_friendly=True,
    ),
]

MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "models" / "std_classifier.keras"
CLASSES_PATH = Path(__file__).resolve().parents[2] / "ml" / "models" / "classes.txt"
LIGHTWEIGHT_MODEL_PATH = Path(__file__).resolve().parent / "model" / "lightweight_image_model.json"
MODEL_CONFIDENCE_THRESHOLD = 0.78
NEGATIVE_CLASSES = {"no_relacionado", "imagen_no_apta", "otra_infeccion"}
_image_model = None
_class_names: list[str] = []
_lightweight_model = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {
        "name": "SaludSexual Bolivia API",
        "status": "ok",
        "docs": "/docs",
    }


@app.post("/chat/messages", response_model=ChatResponse)
def chat_messages(request: ChatRequest):
    text = request.message.lower()
    if "sifilis" in text or "sífilis" in text:
        answer = (
            "La sifilis puede iniciar con una llaga indolora y despues causar "
            "erupciones u otras complicaciones si no se trata. Se confirma con "
            "prueba de laboratorio y suele ser curable con tratamiento medico."
        )
    elif "vih" in text or "sida" in text:
        answer = (
            "El VIH se detecta con pruebas especificas. El preservativo, PrEP "
            "cuando corresponde y pruebas periodicas reducen el riesgo. Con "
            "tratamiento, muchas personas viven saludablemente."
        )
    elif "foto" in text or "imagen" in text or "camara" in text:
        answer = (
            "La imagen solo puede orientar de forma preliminar. Si hay dolor, "
            "llagas, secrecion, fiebre o sangrado, busca atencion medica."
        )
    else:
        answer = (
            "Puedo orientarte sobre ITS, prevencion, pruebas y centros de salud. "
            "Si tienes dolor fuerte, fiebre, secrecion, llagas o exposicion "
            "reciente, acude a un centro de salud."
        )
    return ChatResponse(
        answer=answer,
        safety_notice="Esta orientacion no reemplaza un diagnostico medico.",
        suggested_actions=[
            "Realizar una prueba si hubo exposicion de riesgo",
            "Evitar automedicarse",
            "Consultar un centro cercano",
        ],
    )


@app.post("/chat", response_model=ChatResponse)
def chat_legacy(request: ChatRequest):
    return chat_messages(request)


@app.post("/image/screening", response_model=ImageResult)
async def image_screening(
    image: UploadFile = File(...),
    consent: bool = Form(False),
    audience: str = Form("women"),
):
    if not consent:
        return ImageResult(
            risk_level="No analizado",
            detected_condition=None,
            image_quality="sin_consentimiento",
            probabilities={"imagen_no_apta": 1.0},
            recommendations=[
                "Acepta el consentimiento informado antes de analizar una imagen."
            ],
            medical_notice="No es un diagnostico medico.",
        )

    content = await image.read()
    quality = _image_quality(content)
    if quality != "evaluable":
        return ImageResult(
            risk_level="Imagen no evaluable",
            detected_condition=None,
            image_quality=quality,
            probabilities={"imagen_no_apta": 1.0},
            recommendations=[
                "Toma otra foto con buena luz y enfoque.",
                "No incluyas rostro, documentos u otros datos personales.",
                "Consulta a un profesional si hay dolor, fiebre, secrecion o llagas.",
            ],
            medical_notice="Esto no es un diagnostico medico.",
        )

    prediction = predict_image(content)
    if prediction is None:
        return no_model_result(quality)

    label, confidence, probabilities = prediction
    threshold = get_prediction_threshold()
    if label in NEGATIVE_CLASSES or confidence < threshold:
        return ImageResult(
            risk_level="No se identifican signos evaluables de una ITS en esta imagen",
            detected_condition=None,
            image_quality=quality,
            probabilities={},
            recommendations=[
                "La imagen no muestra suficientes elementos para orientar una condicion especifica.",
                "Si hay dolor, llagas, secrecion, fiebre, picazon intensa o exposicion de riesgo, acude a un centro de salud.",
                "No uses este resultado para descartar una ITS; muchas infecciones requieren prueba de laboratorio.",
            ],
            medical_notice="Esto no es un diagnostico medico.",
        )

    return ImageResult(
        risk_level="Resultado preliminar: requiere confirmacion clinica",
        detected_condition=label,
        image_quality=quality,
        probabilities=probabilities,
        recommendations=[
            "Acude a un centro de salud cercano para una evaluacion presencial.",
            "No te automediques ni uses cremas sin indicacion medica.",
            "Confirma con prueba de laboratorio o revision profesional.",
        ],
        medical_notice=(
            "Esto no es un diagnostico medico. La imagen puede parecerse a varias "
            "condiciones y debe confirmarse con personal de salud."
        ),
    )


@app.post("/image/analyze", response_model=ImageResult)
async def analyze_image_legacy(
    image: UploadFile = File(...),
    consent: bool = Form(False),
    audience: str = Form("women"),
):
    return await image_screening(image=image, consent=consent, audience=audience)


@app.get("/centers", response_model=List[HealthCenter])
def centers(lat: Optional[float] = None, lng: Optional[float] = None, radius: int = 10):
    return CENTERS


@app.get("/health-centers", response_model=List[HealthCenter])
def health_centers_legacy():
    return CENTERS


def _image_quality(content: bytes) -> str:
    try:
        with Image.open(BytesIO(content)) as img:
            width, height = img.size
            grayscale = img.convert("L")
            stat = ImageStat.Stat(grayscale)
            brightness = stat.mean[0]
            contrast = stat.stddev[0]
    except UnidentifiedImageError:
        return "formato_no_valido"

    if width < 300 or height < 300:
        return "resolucion_baja"
    if brightness < 35:
        return "muy_oscura"
    if brightness > 235:
        return "muy_clara"
    if contrast < 12:
        return "poco_contraste_o_desenfocada"
    return "evaluable"


def no_model_result(quality: str) -> ImageResult:
    return ImageResult(
        risk_level="No se identifican signos evaluables de una ITS en esta imagen",
        detected_condition=None,
        image_quality=quality,
        probabilities={},
        recommendations=[
            "Todavia no hay un modelo entrenado y validado conectado al backend.",
            "Agrega imagenes al dataset, entrena el modelo y reinicia el backend.",
            "Si hay sintomas o exposicion de riesgo, acude a un centro de salud.",
        ],
        medical_notice=(
            "Esto no es un diagnostico medico. El prototipo aun no tiene un "
            "modelo clinico validado para identificar enfermedades por imagen."
        ),
    )


def predict_image(content: bytes) -> Optional[tuple[str, float, dict[str, float]]]:
    lightweight_prediction = predict_with_lightweight_model(content)
    if lightweight_prediction is not None:
        return lightweight_prediction

    model = get_image_model()
    if model is None or not _class_names:
        return None
    try:
        with Image.open(BytesIO(content)) as img:
            img = ImageOps.exif_transpose(img).convert("RGB").resize((224, 224))
            array = np.asarray(img, dtype=np.float32)
            batch = np.expand_dims(array, axis=0)
        predictions = model.predict(batch, verbose=0)[0]
    except Exception:
        return None

    best_index = int(np.argmax(predictions))
    label = _class_names[best_index]
    confidence = float(predictions[best_index])
    probabilities = {
        _class_names[index]: round(float(value), 4)
        for index, value in enumerate(predictions)
    }
    return label, confidence, probabilities


def predict_with_lightweight_model(
    content: bytes,
) -> Optional[tuple[str, float, dict[str, float]]]:
    model = get_lightweight_model()
    if model is None:
        return None
    try:
        features = np.asarray(extract_lightweight_features(content), dtype=np.float32)
    except Exception:
        return None

    scores = {}
    for class_name, centroid in model["centroids"].items():
        centroid_array = np.asarray(centroid, dtype=np.float32)
        distance = float(np.linalg.norm(features - centroid_array))
        scores[class_name] = 1.0 / (1.0 + distance)
    total = sum(scores.values())
    if total <= 0:
        return None
    probabilities = {
        class_name: round(score / total, 4) for class_name, score in scores.items()
    }
    label = max(probabilities, key=probabilities.get)
    confidence = float(probabilities[label])
    return label, confidence, probabilities


def extract_lightweight_features(content: bytes) -> list[float]:
    with Image.open(BytesIO(content)) as img:
        img = ImageOps.exif_transpose(img).convert("RGB").resize((224, 224))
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


def get_lightweight_model():
    global _lightweight_model
    if _lightweight_model is not None:
        return _lightweight_model
    if not LIGHTWEIGHT_MODEL_PATH.exists():
        return None
    _lightweight_model = json.loads(LIGHTWEIGHT_MODEL_PATH.read_text(encoding="utf-8"))
    return _lightweight_model


def get_prediction_threshold() -> float:
    lightweight_model = get_lightweight_model()
    if lightweight_model is not None:
        return float(lightweight_model.get("threshold", 0.58))
    return MODEL_CONFIDENCE_THRESHOLD


def get_image_model():
    global _image_model, _class_names
    if _image_model is not None:
        return _image_model
    if tf is None or not MODEL_PATH.exists() or not CLASSES_PATH.exists():
        return None
    _class_names = [
        line.strip()
        for line in CLASSES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    _image_model = tf.keras.models.load_model(MODEL_PATH)
    return _image_model
