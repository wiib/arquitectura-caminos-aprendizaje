# ADR-024 · Recepción de intentos y sesiones en ensayos locales

**Estado:** Extensión experimental autorizada por el autor para pruebas locales.<br>
**Fecha:** 2026-12-29<br>
**Interesados:** Equipo de desarrollo y evaluación, responsables de privacidad<br>
**Norma de Referencia:** ISO/IEC/IEEE 42010, CRN-11, RF-07, RF-14, RNF-08 y RNF-14<br>
**Extiende:** [ADR-002](ADR-002-offline-first-sync.md)

## Contexto

El servidor confirmaba identificadores sin guardar los eventos. La bandeja del cliente podía vaciarse aunque el servidor hubiera perdido todas las respuestas. La ruta tampoco autentica al estudiante.

## Decisión

El servidor devuelve 503 por defecto. Solo el ejecutor local de pruebas con datos ficticios proporciona una base SQLite temporal. Cada lote se procesa en una transacción. El servidor compara el cliente y el contenido de cada intento o sesión con el registro del mismo tipo e identificador. Confirma tras guardar, acepta reenvíos idénticos y revierte el lote entero ante un conflicto (409). Los fallos de almacenamiento producen 503.

## Consecuencias

Se puede perder la confirmación y repetir el envío tras reiniciar el proceso conservando el archivo temporal. La comparación del cliente no acredita identidad. Quedan fuera el despliegue, los datos reales, la consolidación de dominio y la persistencia de Android. Se mantienen las restricciones de ADR-022.

## Alternativas descartadas

Un doble del receptor dejaría la ruta real sin probar. Ignorar cualquier colisión ocultaría discrepancias. Un almacén permanente exigiría controles de acceso y conservación ajenos a este ensayo.

## Referencias

Investigación · Plan · [Modelo](../03_data_model/03_offline_sync_model.md) · [Resultados](../09_evaluation/continuidad-offline.md).
