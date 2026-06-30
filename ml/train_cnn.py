from pathlib import Path
import tensorflow as tf

DATA_DIR = Path("data/processed")
MODEL_DIR = Path("models")
IMG_SIZE = (224, 224)
BATCH_SIZE = 16
SEED = 42

def build_model(class_count: int) -> tf.keras.Model:
    base = tf.keras.applications.EfficientNetB0(include_top=False, weights="imagenet", input_shape=(*IMG_SIZE, 3))
    base.trainable = False
    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = tf.keras.applications.efficientnet.preprocess_input(inputs)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.35)(x)
    outputs = tf.keras.layers.Dense(class_count, activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    return model

def main() -> None:
    train_ds = tf.keras.utils.image_dataset_from_directory(DATA_DIR / "train", image_size=IMG_SIZE, batch_size=BATCH_SIZE, seed=SEED)
    val_ds = tf.keras.utils.image_dataset_from_directory(DATA_DIR / "val", image_size=IMG_SIZE, batch_size=BATCH_SIZE, seed=SEED)
    model = build_model(len(train_ds.class_names))
    MODEL_DIR.mkdir(exist_ok=True)
    callbacks = [tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True), tf.keras.callbacks.ModelCheckpoint(MODEL_DIR / "std_classifier.keras", save_best_only=True)]
    model.fit(train_ds, validation_data=val_ds, epochs=25, callbacks=callbacks)
    model.save(MODEL_DIR / "std_classifier.keras")
    (MODEL_DIR / "classes.txt").write_text("\n".join(train_ds.class_names), encoding="utf-8")

if __name__ == "__main__":
    main()
