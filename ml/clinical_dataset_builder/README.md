# Dataset educativo de imagenes clinicas ITS

Este proyecto busca imagenes clinicas educativas desde fuentes publicas con licencia clara. No usa redes sociales, foros, imagenes privadas ni Google Images directo.

El dataset es educativo y no diagnostico.

## Instalacion en Windows

```powershell
cd "C:\Users\Beyda\OneDrive\Escritorio\avances proyecto\primera prueba\salud_sexual_bolivia\ml\clinical_dataset_builder"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Ejecutar

```powershell
python dataset_downloader.py
```

Al terminar genera:

- `dataset/`
- `metadata.csv`
- `rejected_images.csv`

Si una categoria no tiene suficientes imagenes legales, queda con menos de 20 imagenes. El script no rellena con imagenes dudosas.

## Fuentes incluidas

- Wikimedia Commons por API, solo si la licencia es clara.
- PubMed Central Open Access, solo si el articulo declara una licencia compatible.
- `approved_sources.csv`, para enlaces revisados manualmente de CDC u otras fuentes permitidas.

## Agregar nuevas fuentes permitidas

Para fuentes con API, crea una nueva clase en `sources.py` que devuelva `ImageCandidate`.

Para enlaces revisados manualmente, agrega filas a `approved_sources.csv`:

```csv
image_url,page_url,title,license,author_or_institution,notes
https://.../image.jpg,https://.../page,Clinical image,CC BY 4.0,Institution,syphilis
```

## Revision manual

Antes de entrenar:

1. Abre cada carpeta en `dataset/`.
2. Borra imagenes que no correspondan a la categoria.
3. Borra imagenes con rostro, nombres, documentos, tatuajes identificables o menores.
4. Revisa `metadata.csv` para confirmar licencia y pagina de origen.
5. Usa `rejected_images.csv` para ver que fue omitido y por que.

## Procesamiento aplicado

- Descarga con `User-Agent` educativo.
- Respeta `robots.txt`.
- Rechaza fuentes bloqueadas.
- Requiere licencia clara.
- Redimensiona a 512x512 sin deformar.
- Rellena con fondo neutro.
- Elimina EXIF al guardar nuevo JPG.
- Rechaza imagenes pequenas, corruptas o de muy bajo contraste.
- Evita duplicados con SHA-256 y hash perceptual.
