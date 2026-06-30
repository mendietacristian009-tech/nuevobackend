# Salud Sexual Bolivia

Aplicacion Flutter para salud sexual en Bolivia. Incluye funcionalidades orientadas a chatbot, aprendizaje, centros de atencion y analisis preliminar por imagen.

## Requisitos

- Flutter SDK instalado y configurado.
- Android Studio instalado.
- Android SDK instalado desde Android Studio.
- Un emulador Android configurado o un celular Android con depuracion USB.
- Git instalado.

Para verificar el entorno:

```bash
flutter doctor
```

## Clonar el proyecto

Reemplaza la URL por la direccion real del repositorio en GitHub:

```bash
git clone https://github.com/TU_USUARIO/salud_sexual_bolivia.git
cd salud_sexual_bolivia
```

Si el repositorio mantiene esta carpeta como raiz del proyecto Flutter, abre directamente esta carpeta en Android Studio.

## Abrir en Android Studio

1. Abre Android Studio.
2. Selecciona `File > Open`.
3. Elige la carpeta del proyecto.
4. Espera a que Android Studio detecte Flutter, Dart y Gradle.
5. Ejecuta `flutter pub get` si Android Studio no lo hace automaticamente.

## Sincronizar Gradle

Desde Android Studio:

1. Abre el proyecto.
2. Entra a la carpeta `android` si Android Studio solicita sincronizacion Gradle.
3. Usa `File > Sync Project with Gradle Files`.
4. Espera a que termine la descarga de dependencias.

Desde terminal:

```bash
flutter pub get
cd android
./gradlew build
```

En Windows PowerShell:

```powershell
flutter pub get
cd android
.\gradlew.bat build
```

## Trabajo en equipo con ramas

Para evitar mezclar mal los cambios, trabajen con ramas por tarea:

```bash
git checkout main
git pull origin main
git checkout -b feature/nombre-de-la-tarea
```

Cuando terminen una tarea:

```bash
git add .
git commit -m "Describe el cambio realizado"
git push -u origin feature/nombre-de-la-tarea
```

Luego creen un Pull Request en GitHub hacia `main`. La otra persona debe revisar el cambio antes de fusionarlo. Antes de empezar una nueva tarea, siempre ejecuten `git pull origin main`.
