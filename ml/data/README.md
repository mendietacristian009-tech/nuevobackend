# Dataset de imagenes

Coloca las imagenes originales en `raw/`, separadas por clase:

```text
raw/herpes_genital/
raw/sifilis_lesion/
raw/vph_verrugas/
raw/otra_infeccion/
raw/no_relacionado/
raw/imagen_no_apta/
```

Luego ejecuta:

```powershell
cd ml
python prepare_dataset.py
python train_cnn.py
python export_tflite.py
```

El script `prepare_dataset.py` crea automaticamente:

```text
processed/train/
processed/val/
processed/test/
```

## Reglas importantes

- Usa solo imagenes con consentimiento o licencia compatible.
- No incluyas rostro, nombres, documentos ni datos identificables.
- No mezcles fotos de una misma persona entre train/val/test.
- Incluye suficientes ejemplos de `no_relacionado`, como manos, mesas, piel sana u objetos, para que el modelo aprenda a decir "no corresponde".
- Incluye `imagen_no_apta`, como fotos borrosas, oscuras, demasiado lejanas o sin zona evaluable.
- Antes de usar el modelo en una demo seria, revisa `models/metrics.json` y `models/confusion_matrix.png`.
