import tensorflow as tf
from pathlib import Path

MODEL_DIR = Path("models")
model_path = MODEL_DIR / "std_classifier.keras"
output_path = MODEL_DIR / "std_classifier.tflite"

if not model_path.exists():
    raise SystemExit("No existe models/std_classifier.keras. Entrena primero el modelo.")

model = tf.keras.models.load_model(model_path)
converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
output_path.write_bytes(converter.convert())
print(f"Modelo exportado: {output_path}")
