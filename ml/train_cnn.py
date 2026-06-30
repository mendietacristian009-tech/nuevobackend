import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix

IMG_SIZE = (224, 224)
SEED = 42


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Entrena la CNN de imagenes ITS.")
    parser.add_argument("--data-dir", default="data/processed", type=Path)
    parser.add_argument("--model-dir", default="models", type=Path)
    parser.add_argument("--batch-size", default=16, type=int)
    parser.add_argument("--epochs", default=25, type=int)
    parser.add_argument("--fine-tune-epochs", default=8, type=int)
    return parser.parse_args()


def build_model(class_count: int) -> tf.keras.Model:
    augmentation = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.04),
            tf.keras.layers.RandomZoom(0.08),
            tf.keras.layers.RandomContrast(0.1),
        ],
        name="augmentation",
    )
    base = tf.keras.applications.EfficientNetB0(
        include_top=False,
        weights="imagenet",
        input_shape=(*IMG_SIZE, 3),
    )
    base.trainable = False

    inputs = tf.keras.Input(shape=(*IMG_SIZE, 3))
    x = augmentation(inputs)
    x = tf.keras.applications.efficientnet.preprocess_input(x)
    x = base(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.35)(x)
    outputs = tf.keras.layers.Dense(class_count, activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main() -> None:
    args = parse_args()
    train_dir = args.data_dir / "train"
    val_dir = args.data_dir / "val"
    test_dir = args.data_dir / "test"
    ensure_dataset_exists(train_dir, val_dir, test_dir)

    train_ds = load_split(train_dir, args.batch_size, shuffle=True)
    val_ds = load_split(val_dir, args.batch_size, shuffle=False)
    test_ds = load_split(test_dir, args.batch_size, shuffle=False)
    class_names = train_ds.class_names

    train_ds = optimize_dataset(train_ds)
    val_ds = optimize_dataset(val_ds)
    test_ds = optimize_dataset(test_ds)

    args.model_dir.mkdir(exist_ok=True)
    model = build_model(len(class_names))
    callbacks = [
        tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
        tf.keras.callbacks.ModelCheckpoint(
            args.model_dir / "std_classifier.keras", save_best_only=True
        ),
    ]
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        callbacks=callbacks,
    )

    model.save(args.model_dir / "std_classifier.keras")
    (args.model_dir / "classes.txt").write_text(
        "\n".join(class_names), encoding="utf-8"
    )
    (args.model_dir / "classes.json").write_text(
        json.dumps(class_names, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    evaluate(model, test_ds, class_names, args.model_dir)
    save_history(history, args.model_dir)


def ensure_dataset_exists(*dirs: Path) -> None:
    missing = [str(path) for path in dirs if not path.exists()]
    if missing:
        raise SystemExit(
            "Falta preparar el dataset. Ejecuta primero: python prepare_dataset.py"
        )


def load_split(path: Path, batch_size: int, shuffle: bool):
    return tf.keras.utils.image_dataset_from_directory(
        path,
        image_size=IMG_SIZE,
        batch_size=batch_size,
        shuffle=shuffle,
        seed=SEED,
    )


def optimize_dataset(dataset):
    return dataset.cache().prefetch(tf.data.AUTOTUNE)


def evaluate(
    model: tf.keras.Model, test_ds, class_names: list[str], model_dir: Path
) -> None:
    y_true: list[int] = []
    y_pred: list[int] = []
    for images, labels in test_ds:
        predictions = model.predict(images, verbose=0)
        y_true.extend(labels.numpy().tolist())
        y_pred.extend(np.argmax(predictions, axis=1).tolist())

    report = classification_report(
        y_true,
        y_pred,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    (model_dir / "metrics.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    plot_confusion_matrix(y_true, y_pred, class_names, model_dir / "confusion_matrix.png")
    print(classification_report(y_true, y_pred, target_names=class_names, zero_division=0))


def plot_confusion_matrix(
    y_true: list[int], y_pred: list[int], class_names: list[str], output: Path
) -> None:
    matrix = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
    fig, ax = plt.subplots(figsize=(9, 8))
    image = ax.imshow(matrix, cmap="Blues")
    fig.colorbar(image, ax=ax)
    ax.set_xticks(range(len(class_names)), labels=class_names, rotation=45, ha="right")
    ax.set_yticks(range(len(class_names)), labels=class_names)
    ax.set_xlabel("Prediccion")
    ax.set_ylabel("Real")
    ax.set_title("Matriz de confusion")
    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):
            ax.text(col, row, matrix[row, col], ha="center", va="center")
    fig.tight_layout()
    fig.savefig(output, dpi=160)
    plt.close(fig)


def save_history(history, model_dir: Path) -> None:
    serializable = {
        key: [float(value) for value in values]
        for key, values in history.history.items()
    }
    (model_dir / "history.json").write_text(
        json.dumps(serializable, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
