# ADR-022: Protección de los Datos del Menor: Minimización, Seudónimo y Cifrado de la Plataforma

* **Estado:** Aceptado por el autor (2026-11-23; redactado por el asistente a su pedido); pendiente de ratificación del compañero y del tutor
* **Fecha:** 2026-11-23
* **Interesados:** Estudiante EGB Superior (STK-02), Docente STEM, FinOps / Admin (STK-05), Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / OWASP MASVS (STORAGE, NETWORK, PRIVACY) / Ley Orgánica de Protección de Datos Personales del Ecuador (2021)
* **Extiende:** [ADR-002](ADR-002-offline-first-sync.md), [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)
* **Requisito:** RNF-14 (privacidad y protección de datos del menor), CRN-18
* **Detalle:** FINDINGS-privacidad-rnf14.md

---

## Contexto

RNF-14 pide minimización, cifrado en tránsito con TLS 1.3 y cifrado de los datos locales en reposo. Era el único
requisito sin decisión registrada (violación de CR-03) y el informe de validez lo daba por no cumplido, porque ningún
prototipo implementa cifrado propio en reposo.

Al revisar el código (hallazgos, §1) se ve que el sistema guarda muy poco del estudiante: en el teléfono, un apodo de
hasta 15 caracteres, un `client_id` UUIDv4 generado en el propio teléfono, el código de clase y el nombre del curso, en
el almacenamiento interno de la app; la base SQLite solo indexa los caminos instalados. La excepción era el registro de
interacciones (`edge_interactivo.csv`), que la app escribía en su almacenamiento externo en cada retroalimentación, con la
actividad, la opción elegida, el acierto y el `ANDROID_ID` del teléfono; desde el 2026-11-23 solo lo escribe la
compilación de depuración (Consecuencias). La nube no persiste ningún dato
del estudiante y los modelos externos no reciben ni el apodo ni el `client_id`. La compilación de entrega de la app ya
prohíbe el tráfico sin cifrar y desactiva las copias de seguridad. Lo que faltaba era una decisión que fijara estas
reglas y dijera de qué depende el cifrado.

La documentación oficial de Android indica que todo teléfono lanzado con Android 10 o posterior debe usar cifrado
basado en archivos, con el almacenamiento cifrado por credencial como ubicación por defecto, y que el almacenamiento
interno de la app está cifrado desde Android 10; también que TLS 1.3 está activo por defecto desde Android 10 y que
el tráfico sin cifrar está desactivado por defecto desde Android 9. La biblioteca de cifrado de Jetpack
(`security-crypto`) quedó obsoleta en 2025 en favor de las API de la plataforma y de Android Keystore. La LOPDP define
la seudonimización (art. 4), exige minimización (art. 10 e) y lista el cifrado y la seudonimización entre las medidas
de seguridad (art. 37). Fuentes y citas en los hallazgos (§2).

## Decisión

1. **Minimización.** El teléfono guarda solo lo necesario para funcionar sin conexión: apodo, `client_id`, código de
   clase, nombre del curso, URL del servidor y los caminos aprobados. No se guardan nombres reales, correos, fotos ni
   ubicación. La nube no persiste datos del estudiante; cuando reciba intentos o dominio (`sync_outbox`), solo con el
   `client_id`.
2. **Seudónimo.** El estudiante se identifica ante la nube solo con el `client_id`, un UUIDv4 que genera el teléfono.
   El código de clase identifica el curso, no al estudiante. El apodo nunca sale del teléfono, y ni el apodo ni el
   `client_id` se envían a los modelos externos (contratos con `additionalProperties: false`).
3. **Cifrado en reposo por la plataforma.** Todo dato del estudiante se guarda en el almacenamiento interno de la app
   (`SharedPreferences` privadas, SQLite y `filesDir`), que Android cifra en los teléfonos lanzados con Android 10 o
   posterior. Queda prohibido guardar datos del estudiante en `getExternalFilesDir` o en almacenamiento compartido. Se
   mantiene `android:allowBackup="false"`.
4. **Cifrado en tránsito.** La compilación de entrega solo permite HTTPS (`cleartextTrafficPermitted="false"`); la de
   depuración permite HTTP únicamente hacia el servidor de desarrollo. El servidor se publica detrás de HTTPS con
   TLS 1.3, que Android 10 o posterior negocia por defecto.
5. **Condición para datos de aprendizaje.** Cuando la app guarde intentos, dominio o perfil (`sync_outbox`), esos datos
   se cifran además en la app con una clave de Android Keystore antes de escribirlos, y esa implementación se registra
   como enmienda de este ADR. No se agrega una dependencia de cifrado (como SQLCipher) sin aprobación.

## Consecuencias

### Positivas

- RNF-14 tiene decisión y la violación de CR-03 desaparece: los 47 requisitos quedan trazados a una decisión.
- El cifrado en reposo y en tránsito no agrega código propio ni dependencias: lo dan la plataforma y la configuración
  de red que la app ya tiene.
- La minimización reduce el daño de cualquier fuga: lo que hoy guarda el sistema no identifica al estudiante salvo el
  apodo, que él mismo elige.

### Negativas / Mitigaciones

- **RNF-14 queda «Parcial», no «Cumple».** El cifrado en reposo depende de que el teléfono se haya lanzado con Android 10
  o posterior. Desde el 2026-11-23 la app declara `minSdk = 29` (CB-D3; antes 28 por el Galaxy J4+, que quedó fuera de la
  muestra), así que solo se instala en Android 10 o posterior, como dice la especificación de la app. Queda un resto: la
  documentación de Android garantiza el cifrado basado en archivos para los teléfonos *lanzados* con Android 10, no para
  los que se actualizaron a esa versión.
- **El apodo es texto libre** y un estudiante puede escribir su nombre real. Desde el 2026-11-23 (CB-D4) la pantalla de
  ingreso pide «Inventa un apodo; no escribas tu nombre real.», pero no lo impide.
- **El cifrado de la plataforma no protege un teléfono desbloqueado y compartido.** La defensa es la minimización; el PIN
  opcional de la especificación de la app no está implementado.
- **No se verificó la versión de TLS que negocia el servidor publicado**; la app solo garantiza que no haya tráfico sin
  cifrar.
- **Registro de interacciones solo en depuración (2026-11-23, CB-D5).** `edge_interactivo.csv` (y `edge_ayuda_modelo.csv`,
  de ADR-020) llevan datos de aprendizaje con el `ANDROID_ID` y se escriben en `getExternalFilesDir`. Desde esta fecha
  solo los escribe la compilación de depuración (`InteractionLogPolicy`, `InteractionLogPolicyTest`), así que la de
  entrega cumple el punto 3. Quien use la de depuración con estudiantes reales vuelve a guardar esos datos fuera del
  almacenamiento interno.
- **La autorización del representante legal** que exige la LOPDP para tratar datos de menores (art. 21) es un proceso
  institucional fuera de la arquitectura.

## Alternativas Descartadas

- **Cifrado propio de la app con Android Keystore desde ya:** se pospone (punto 5 de la decisión). Hoy no hay datos de
  aprendizaje en el teléfono, y cifrar el apodo y el código de clase añade código de claves sin reducir un riesgo que
  la plataforma ya cubre en Android 10 o posterior.
- **Base cifrada con SQLCipher:** descartada por ahora porque es una dependencia nativa nueva (requiere aprobación) para
  una base que solo indexa caminos publicados.
- **Jetpack `security-crypto` (`EncryptedSharedPreferences`):** descartada porque sus API están obsoletas desde 2025 en
  favor de las de la plataforma y de Android Keystore.
- **Mantener RNF-14 sin decisión:** descartada porque deja la violación de CR-03 y ninguna regla sobre dónde se guardan
  los datos del menor.

## Referencias

- FINDINGS-privacidad-rnf14.md: evidencia local con `ruta:línea`,
  fuentes [R1]–[R7] y opciones.
- Android Developers, «Access app-specific files»; AOSP, «File-based encryption»; Android Developers, «Behavior
  changes: all apps» (Android 10) y «Network security configuration»; notas de versión de AndroidX `security-crypto`.
- OWASP MASVS: MASVS-STORAGE-1, MASVS-STORAGE-2, MASVS-NETWORK-1 y MASVS-PRIVACY-1.
- Ley Orgánica de Protección de Datos Personales, Registro Oficial, Quinto Suplemento n.º 459 (26 de mayo de 2021),
  arts. 4, 10 e), 21 y 37.
- [RNF-14](../01_requirements/02_non_functional_requirements.md), [RTM](../07_traceability/01_requirement_traceability_matrix.md),
  [modelo de sincronización](../03_data_model/03_offline_sync_model.md),
  [vista de despliegue](../06_views/04_deployment_view.md).
