# Privacidad: filtrado y vencimiento del historial

Actualización del 01/12/2026. Este control forma parte de EP3; no implementa el chat ni la carga documental propuestos para ET.

## Flujo implementado

```mermaid
flowchart TD
    A[Entrada en la API] --> B[Validar tamaño y contrato]
    B --> C[Filtrar identificadores detectables]
    C --> D[Recuperación y modelo]
    D --> E[Validar respuesta y citas]
    E --> F[Filtrar datos en la respuesta]
    F --> G[Revisión humana]
    F --> H[Segundo filtro obligatorio en SQLite]
    H --> I[Ventana, resumen y borradores con vencimiento]
    I --> J[Eliminar hilo y borradores al vencer]
```

`catia/privacy.py` concentra las reglas para evitar diferencias entre el filtro de entrada y el de registros. No guarda el valor original ni un diccionario para reconstruirlo. Un ejemplo ficticio:

- Entrada: «Mi RUT es 123456789; no conecta la VPN».
- Consulta utilizada: «Mi RUT es [RUT]; no conecta la VPN».

Se reconocen RUT con puntos, guion, espacios, K o sin separadores, sin exigir dígito verificador válido; correos; teléfonos chilenos con +56 o campos etiquetados (también «fono»); claves etiquetadas o expresadas como «mi clave es Hola123», Bearer y ciertos tokens de API. Nombres y direcciones se filtran cuando aparecen como campos `nombre: …;` o `dirección: …;`. Los campos deben separarse con punto, coma, punto y coma o salto de línea. Claves con espacios deben estar entre comillas para detectarse completas.

No es reconocimiento universal de personas: una frase como «soy Ana y vivo cerca del hospital» puede contener datos personales no detectados. Un número de ocho o nueve dígitos también puede ser una factura y quedar oculto por precaución. No se presenta como anonimización completa ni como certificación de cumplimiento legal.

## Barreras de persistencia

1. El agente filtra la consulta antes de buscar y llamar al modelo.
2. El borrador se filtra después de validar evidencia y antes de entregarlo o guardarlo. Si el texto filtrado incumple el contrato, se aplica la abstención existente.
3. `MemoryStore.append()` y `save_draft()` filtran de nuevo, incluso cuando se invocan directamente sin pasar por el agente. Se cubren mensaje, respuesta, resumen y campos anidados del borrador.
4. Las trazas JSON y JSONL usan el filtro común. Las trazas técnicas no necesitan guardar el cuerpo completo de la consulta. Los errores HTTP 422 no devuelven el `input` original ni su contexto interno.
5. Al iniciar `MemoryStore`, los registros anteriores de SQLite se refiltran sin imprimir su contenido ni crear una copia con los datos originales.

La API recibe el texto original transitoriamente en memoria; esta implementación no promete borrado seguro de RAM. El navegador conserva el texto que se escribe en el formulario, pero la app solo guarda el UUID del hilo en localStorage. El cifrado no está implementado por este filtro: la base SQLite contiene texto filtrado, no una base cifrada.

## Caducidad y eliminación

Configurar en `.env` y reiniciar:

```dotenv
CATIA_MEMORY_TTL_HOURS=24
```

Es una política del prototipo, no un plazo impuesto por ley. La sesión recibe `expires_at` al crearse. Conversar no renueva el plazo: al vencer se eliminan conjuntamente la ventana, el resumen y todos los borradores de esa sesión. La interfaz muestra el vencimiento. Una consulta a un hilo vencido devuelve 404 y permite iniciar uno nuevo al reenviar.

La limpieza se ejecuta al arrancar, en accesos a memoria y cada 60 segundos mientras FastAPI está encendido. Con la aplicación apagada no hay proceso limpiando: se elimina al siguiente arranque. Las llamadas directas a MemoryStore no tienen tarea periódica propia. El TTL configurado aplica a sesiones nuevas; las existentes conservan su fecha de vencimiento. El botón de borrado manual continúa disponible.

Las bases anteriores no tenían fecha de creación: la migración asigna una sola vez `última actualización + TTL`. Si ese plazo ya venció, elimina el hilo. SQLite usa `secure_delete=ON`; no se garantiza borrado forense en discos, snapshots, copias de seguridad ni archivos exportados previamente. Las trazas técnicas tienen una retención separada y no se eliminan por este TTL.

## Evidencia y demostración

`tests/test_privacy.py` comprueba variantes de RUT, preservación de la pregunta e identificadores técnicos, doble filtro SQLite, resúmenes y borradores, migración de datos antiguos, borrado de sesiones y notas, limpieza sin solicitudes, respuesta del modelo con datos personales y errores HTTP sin reflejar el cuerpo. Son datos ficticios y un generador de prueba; no se usaron datos de clientes ni inferencia real para esta regresión. Resultado completo: `reports/tests_ep3.xml`.

La comprobación en Edge quedó en `reports/browser_privacy.json`: formulario, valores sustituidos en memoria, fecha de vencimiento visible y limpieza de la vista cuando el servidor informa que el hilo ya no existe. Ejecutable con `python -m scripts.check_browser_privacy` y el navegador CDP de pruebas abierto. Reiniciar la API después de actualizar: un servidor anterior no conoce la nueva columna de caducidad.

Para mostrarlo en clase:

1. Iniciar CAT-IA y abrir un hilo nuevo en modo demostración.
2. Enviar «Mi factura tiene un cobro duplicado; mi RUT es 123456789; correo persona@example.com».
3. Abrir **Ver memoria de la conversación**: mostrar `[RUT]` y `[EMAIL]`, sin los valores originales.
4. Mostrar la fecha de vencimiento del hilo. Explicar que escribir de nuevo no la renueva.
5. Usar **Borrar hilo** y comprobar que la memoria desaparece. Las pruebas automatizadas simulan el paso de 24 horas sin esperar ni alterar el reloj del computador.

Frase para la defensa: «Aplicamos minimización por patrones antes del modelo y nuevamente al almacenar. El historial caduca y sus borradores se eliminan juntos. Esto reduce datos innecesarios, pero no reconoce toda información personal ni sustituye los controles legales, permisos y cifrado que requeriría un despliegue real».
