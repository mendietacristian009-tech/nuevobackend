from io import BytesIO
from typing import List, Optional

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageStat, UnidentifiedImageError
from pydantic import BaseModel, Field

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


@app.get("/health")
def health():
    return {"status": "ok"}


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

    probabilities = _mock_probabilities(content, audience)
    detected_condition = max(probabilities, key=probabilities.get)
    return ImageResult(
        risk_level="Resultado preliminar: requiere confirmacion clinica",
        detected_condition=detected_condition,
        image_quality=quality,
        probabilities=probabilities,
        recommendations=[
            "Acude a un centro de salud cercano para una evaluacion presencial.",
            "Evita relaciones sexuales hasta recibir orientacion profesional.",
            "No te automediques ni uses cremas sin indicacion medica.",
        ],
        medical_notice=(
            "Esto no es un diagnostico medico. La imagen puede ser insuficiente "
            "o parecerse a varias condiciones diferentes."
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


def _mock_probabilities(content: bytes, audience: str) -> dict[str, float]:
    # Simulacion deterministica hasta conectar un modelo entrenado y validado.
    seed = sum(content[:4096]) % 100
    if audience == "men":
        classes = [
            "balanitis",
            "herpes_genital",
            "vph_verrugas",
            "sifilis_lesion",
            "otra_infeccion",
        ]
    else:
        classes = [
            "herpes_genital",
            "vph_verrugas",
            "sifilis_lesion",
            "candidiasis_vaginal",
            "otra_infeccion",
        ]
    scores = [((seed + index * 17) % 37) + 10 for index, _ in enumerate(classes)]
    total = float(sum(scores))
    return {
        name: round(score / total, 2)
        for name, score in sorted(
            zip(classes, scores), key=lambda item: item[1], reverse=True
        )
    }
