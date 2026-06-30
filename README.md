# SaludSexual Bolivia

Proyecto base para una app Flutter de salud sexual con chatbot orientativo, analisis preliminar por imagen, aprendizaje y centros de salud.

La app orienta y educa, no diagnostica.

## Estructura

- `frontend/`: aplicacion Flutter para Android.
- `backend/`: API FastAPI para chat, centros y analisis preliminar de imagen.
- `docs/`: notas de arquitectura, produccion y dataset.
- `ml/`: carpeta reservada para modelos entrenados.

## Ejecutar el backend

Desde la carpeta raiz:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Prueba en el navegador:

```text
http://127.0.0.1:8000/docs
```

## Backend real para la APK

Para que la app funcione sin USB, el backend debe estar publicado en internet con HTTPS.

Opcion recomendada para este prototipo:

1. Sube este repositorio completo a GitHub.
2. En Render, crea un `Blueprint` usando `render.yaml` o crea un Web Service Docker con `rootDir: backend`.
3. Espera a que Render entregue una URL parecida a:

```text
https://salud-sexual-bolivia-api.onrender.com
```

4. Verifica:

```text
https://salud-sexual-bolivia-api.onrender.com/health
```

5. Compila la APK apuntando a esa URL:

```powershell
cd frontend
.\build_production_apk.ps1 -ApiBaseUrl "https://salud-sexual-bolivia-api.onrender.com"
```

La APK final queda en:

```text
frontend/build/app/outputs/flutter-apk/app-release.apk
```

Endpoints principales:

- `POST /chat/messages`
- `POST /image/screening`
- `GET /centers`

Tambien se mantienen rutas antiguas de compatibilidad:

- `POST /chat`
- `POST /image/analyze`
- `GET /health-centers`

## Ejecutar el frontend

En otra terminal:

```powershell
cd frontend
flutter pub get
flutter run
```

La app usa por defecto:

```text
http://127.0.0.1:8000
```

Si pruebas en un emulador Android y no conecta con el backend local, cambia temporalmente la URL del `ApiClient` a:

```text
http://10.0.2.2:8000
```

## Analisis por imagen

El flujo actual es:

1. El usuario selecciona Mujer o Varon como contexto.
2. Toma una foto o elige una imagen de la galeria.
3. Acepta el consentimiento para enviar la imagen.
4. La API valida calidad basica de imagen.
5. La API devuelve un resultado preliminar con `detected_condition`, `risk_level`, `image_quality`, `probabilities` y recomendaciones.

Por ahora el clasificador es una simulacion deterministica. Sirve para demostrar el flujo completo, pero debe reemplazarse por un modelo entrenado y validado con datos eticos antes de usarlo en produccion.

## GitHub

Para subir el proyecto completo, inicializa Git en esta carpeta raiz, no solo dentro de `frontend/`. Asi se suben tambien `backend/`, `docs/` y `ml/`.
