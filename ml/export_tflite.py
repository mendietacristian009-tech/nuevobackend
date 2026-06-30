from pathlib import Path
import tensorflow as tf

model = tf.keras.models.load_model(Path("models/std_classifier.keras"))
converter = tf.lite.TFLiteConverter.from_keras_model(model)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
Path("models/std_classifier.tflite").write_bytes(converter.convert())
