# Fuentes de imagenes

No uses imagenes descargadas al azar de Google, articulos, blogs o redes sociales.

Fuentes que puedes revisar manualmente:

- STI Atlas: imagenes gratuitas para ensenanza, pero pide no redistribuirlas y no alterarlas salvo redimensionar. No las subas a GitHub.
- CDC STI Picture Cards: recurso educativo con imagenes graficas para profesionales/educacion. Revisa las condiciones de uso antes de entrenar.
- National STD Curriculum Image Library: biblioteca educativa de ITS. Revisa permisos antes de usar en entrenamiento.
- Dataset propio: imagenes con consentimiento explicito, anonimizadas, sin rostro ni identificadores.

Para el proyecto, lo mas seguro es:

1. Guardar las imagenes localmente en carpetas privadas.
2. Importarlas con `python import_images.py`.
3. No subir `ml/data/raw` ni `ml/data/processed` a GitHub.
4. Documentar de donde viene cada grupo de imagenes y su permiso/licencia.

Ejemplo:

```powershell
python import_images.py "C:\ruta\a\imagenes_herpes" herpes_genital
python import_images.py "C:\ruta\a\imagenes_sifilis" sifilis_lesion
python import_images.py "C:\ruta\a\imagenes_vph" vph_verrugas
python import_images.py "C:\ruta\a\fotos_manos_mesas_piel_sana" no_relacionado
python import_images.py "C:\ruta\a\fotos_borrosas_oscuras" imagen_no_apta
```
