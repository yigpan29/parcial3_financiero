# Ejecucion de los casos documentados

Fuente: `CASOS_PRUEBA_CLASIFICACION_CUENTAS.md`. SHA-256: `eead949d68f4a387b46745d601b94927f4843263291bdb5e74d6c4b57c1c8ae6`.

Se ejecutan los datos literales y las expectativas vigentes del documento. Los casos P usan POST reales con FastAPI y SQLite temporal: cada alta se comprueba y revierte. Las matrices usan el validador real; los casos A usan la vista previa HTTP y los F usan el motor puro. No se usa PostgreSQL, navegador ni la base del usuario.

Resultados actuales: 9 de 45 altas P aceptadas y 36 bloqueadas. Los 14 casos E se rechazan. Los 19 casos financieros con fichas permitidas concilian; las fichas artificiales F18 y F19 se rechazan antes de guardar. Los datos crudos se ejecutan tambien en el motor para documentar su efecto.

**Una prueba negativa pasa cuando rechaza la entrada indicada. Aceptada y prueba aprobada no significan lo mismo. Toda diferencia con este documento vigente necesita revision.**

| Grupo | Ejecutados | Coinciden con el documento | Difieren del documento |
|---|---:|---:|---:|
| Formulario P: coincidencia de aceptacion y ficha | 45 | 45 | 0 |
| MX: coincidencia de las expectativas | 112 | 112 | 0 |
| L: coincidencia de las expectativas | 8 | 8 | 0 |
| T: coincidencia de las expectativas | 88 | 88 | 0 |
| E: coincidencia de las expectativas | 14 | 14 | 0 |
| Propuestas A: coincidencia de campos | 192 | 192 | 0 |
| Numericos F: coincidencia de cinco totales | 21 | 21 | 0 |

## Casos P: resultado individual

| Caso | Codigo | Documento | HTTP actual | Diferencias | Motivo / revision |
|---|---|---|---:|---|---|
| P01 | 1.1.05.04 | Acepta | 201 | Coincide |  |
| P02 | 2.1.08.02 | Acepta | 201 | Coincide |  |
| P03 | 2.1.02.04 | Bloquea | 422 | Coincide | Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta. |
| P04 | 2.1.02.04 | Acepta | 201 | Coincide |  |
| P05 | 2.1.02.04 | Acepta | 201 | Coincide |  |
| P06 | 1.2.14 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible.; Las cuentas de 1.2 usan mas de un rubro (Activos fijos, Otros activos): elija el rubro de la cuenta nueva. |
| P07 | 1.2.14 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible. |
| P08 | 1.2.14 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible. |
| P09 | 6.1.14 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; El codigo 6.1.14 esta reservado por su historial. Use el siguiente codigo disponible.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta. |
| P10 | 6.1.14 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; El codigo 6.1.14 esta reservado por su historial. Use el siguiente codigo disponible. |
| P11 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P12 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; La etiqueta depreciacion requiere un tratamiento de flujo compatible: ajuste_no_monetario. |
| P13 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P14 | 4.3.05 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Las cuentas de 4.3 usan mas de un rubro (Ingresos no operativos, Ingresos operativos): elija el rubro de la cuenta nueva. |
| P15 | 4.3.05 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P16 | 4.3.05 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P17 | 4.4.03 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Las cuentas de 4.4 usan mas de un rubro (Devoluciones y descuentos, Ingresos operativos): elija el rubro de la cuenta nueva. |
| P18 | 4.4.03 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; La etiqueta correctora requiere marcar contracuenta y revisar su naturaleza.; Las devoluciones y descuentos sobre ventas son contracuentas de ingresos. |
| P19 | 4.4.03 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P20 | 6.4.05 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Las cuentas de 6.4 usan mas de un rubro (Gastos y pérdidas no operativos, Gastos de operación, Impuesto sobre la renta): elija el rubro de la cuenta nueva. |
| P21 | 6.4.05 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P22 | 3.2.02 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P23 | 1.2.13.01 | Bloquea | 422 | Coincide | 1.2.13 es una cuenta especifica y no admite subcuentas. Puede convertirla en cuenta general, que conserva su saldo directo y admite subcuentas, marcando la opcion correspondiente; no se crean subcuentas innecesarias solo para poder capturar un saldo. |
| P24 | 1.2.13.01 | Acepta | 201 | Coincide |  |
| P25 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos. |
| P26 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos. |
| P27 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos. |
| P28 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos. |
| P29 | 1.2.11.06 | Bloquea | 422 | Coincide | El codigo 1.2.11.06 esta reservado por su historial. Use el siguiente codigo disponible.; Las cuentas de 1.2.11 usan mas de un rubro (Activos fijos, Otros activos): elija el rubro de la cuenta nueva. |
| P30 | 1.2.11.06 | Bloquea | 422 | Coincide | El codigo 1.2.11.06 esta reservado por su historial. Use el siguiente codigo disponible. |
| P31 | 1.1.05.04 | Acepta | 201 | Coincide |  |
| P32 | 1.1.5.4 | Acepta | 201 | Coincide |  |
| P33 | 2.1.03.03 | Acepta | 201 | Coincide |  |
| P34 | 2.1.04.04 | Bloquea | 422 | Coincide | El codigo 2.1.04.04 esta reservado por su historial. Use el siguiente codigo disponible. |
| P35 | 1.3.01.01 | Acepta | 201 | Coincide |  |
| P36 | 6.5.04 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P37 | 5.3.11 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta. |
| P38 | 5.2.04 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P39 | 6.7.02 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P40 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; La etiqueta deuda no es compatible con el rubro gasto_operativo.; La etiqueta inventario no es compatible con el rubro gasto_operativo. |
| P41 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; La etiqueta deuda no es compatible con el rubro gasto_operativo.; La etiqueta inventario no es compatible con el rubro gasto_operativo. |
| P42 | 3.3.01 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P43 | 3.3.01 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo. |
| P44 | 1.1.05.04 | Bloquea | 422 | Coincide | El tratamiento de flujo financiamiento no es compatible con el rubro activo_corriente. |
| P45 | 6.1.90 | Bloquea | 422 | Coincide | Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.; La etiqueta intereses requiere un tratamiento de flujo compatible: utilidad_neta. |

## Matrices, tipos, etiquetas y errores

MX usa cuentas de cuatro segmentos bajo los agrupadores temporales de prueba `1.90.01` a `6.90.01`. Se crean y revierten dentro de un savepoint. T usa un codigo de gasto de cuatro segmentos y habilita su padre en los parametros de validacion. Asi los errores de formato no ocultan las reglas financieras.

### MX

| Caso | Codigo | Acepta ahora | Errores | Flujo documentado | Flujo resuelto |
|---|---|---|---|---|---|
| MX001 | 1.90.01.01 | Si | Ninguno | operacion | operacion |
| MX002 | 1.90.01.02 | Si | Ninguno | inversion | inversion |
| MX003 | 1.90.01.03 | No | cashflow_bucket | financiamiento | financiamiento |
| MX004 | 1.90.01.04 | Si | Ninguno | conciliacion_caja | conciliacion_caja |
| MX005 | 1.90.01.05 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX006 | 1.90.01.06 | Si | Ninguno | sin_flujo | sin_flujo |
| MX007 | 1.90.01.07 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX008 | 1.90.01.08 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX009 | 1.90.01.09 | No | cashflow_bucket | operacion | operacion |
| MX010 | 1.90.01.10 | Si | Ninguno | inversion | inversion |
| MX011 | 1.90.01.11 | No | cashflow_bucket | financiamiento | financiamiento |
| MX012 | 1.90.01.12 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX013 | 1.90.01.13 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX014 | 1.90.01.14 | Si | Ninguno | sin_flujo | sin_flujo |
| MX015 | 1.90.01.15 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX016 | 1.90.01.16 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX017 | 1.90.01.17 | Si | Ninguno | operacion | operacion |
| MX018 | 1.90.01.18 | Si | Ninguno | inversion | inversion |
| MX019 | 1.90.01.19 | No | cashflow_bucket | financiamiento | financiamiento |
| MX020 | 1.90.01.20 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX021 | 1.90.01.21 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX022 | 1.90.01.22 | Si | Ninguno | sin_flujo | sin_flujo |
| MX023 | 1.90.01.23 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX024 | 1.90.01.24 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX025 | 2.90.01.01 | Si | Ninguno | operacion | operacion |
| MX026 | 2.90.01.02 | No | cashflow_bucket | inversion | inversion |
| MX027 | 2.90.01.03 | Si | Ninguno | financiamiento | financiamiento |
| MX028 | 2.90.01.04 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX029 | 2.90.01.05 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX030 | 2.90.01.06 | Si | Ninguno | sin_flujo | sin_flujo |
| MX031 | 2.90.01.07 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX032 | 2.90.01.08 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX033 | 2.90.01.09 | Si | Ninguno | operacion | operacion |
| MX034 | 2.90.01.10 | No | cashflow_bucket | inversion | inversion |
| MX035 | 2.90.01.11 | Si | Ninguno | financiamiento | financiamiento |
| MX036 | 2.90.01.12 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX037 | 2.90.01.13 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX038 | 2.90.01.14 | Si | Ninguno | sin_flujo | sin_flujo |
| MX039 | 2.90.01.15 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX040 | 2.90.01.16 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX041 | 3.90.01.01 | No | cashflow_bucket | operacion | operacion |
| MX042 | 3.90.01.02 | No | cashflow_bucket | inversion | inversion |
| MX043 | 3.90.01.03 | Si | Ninguno | financiamiento | financiamiento |
| MX044 | 3.90.01.04 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX045 | 3.90.01.05 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX046 | 3.90.01.06 | Si | Ninguno | sin_flujo | sin_flujo |
| MX047 | 3.90.01.07 | Si | Ninguno | cierre_sin_flujo | cierre_sin_flujo |
| MX048 | 3.90.01.08 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX049 | 3.90.01.09 | No | cashflow_bucket | operacion | operacion |
| MX050 | 3.90.01.10 | No | cashflow_bucket | inversion | inversion |
| MX051 | 3.90.01.11 | No | cashflow_bucket | financiamiento | financiamiento |
| MX052 | 3.90.01.12 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX053 | 3.90.01.13 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX054 | 3.90.01.14 | Si | Ninguno | sin_flujo | sin_flujo |
| MX055 | 3.90.01.15 | Si | Ninguno | cierre_sin_flujo | cierre_sin_flujo |
| MX056 | 3.90.01.16 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| MX057 | 4.90.01.01 | No | cashflow_bucket | operacion | operacion |
| MX058 | 4.90.01.02 | No | cashflow_bucket | inversion | inversion |
| MX059 | 4.90.01.03 | No | cashflow_bucket | financiamiento | financiamiento |
| MX060 | 4.90.01.04 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX061 | 4.90.01.05 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX062 | 4.90.01.06 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX063 | 4.90.01.07 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX064 | 4.90.01.08 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX065 | 4.90.01.09 | No | cashflow_bucket | operacion | operacion |
| MX066 | 4.90.01.10 | No | cashflow_bucket | inversion | inversion |
| MX067 | 4.90.01.11 | No | cashflow_bucket | financiamiento | financiamiento |
| MX068 | 4.90.01.12 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX069 | 4.90.01.13 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX070 | 4.90.01.14 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX071 | 4.90.01.15 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX072 | 4.90.01.16 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX073 | 5.90.01.01 | No | cashflow_bucket | operacion | operacion |
| MX074 | 5.90.01.02 | No | cashflow_bucket | inversion | inversion |
| MX075 | 5.90.01.03 | No | cashflow_bucket | financiamiento | financiamiento |
| MX076 | 5.90.01.04 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX077 | 5.90.01.05 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| MX078 | 5.90.01.06 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX079 | 5.90.01.07 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX080 | 5.90.01.08 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX081 | 6.90.01.01 | No | cashflow_bucket | operacion | operacion |
| MX082 | 6.90.01.02 | No | cashflow_bucket | inversion | inversion |
| MX083 | 6.90.01.03 | No | cashflow_bucket | financiamiento | financiamiento |
| MX084 | 6.90.01.04 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX085 | 6.90.01.05 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| MX086 | 6.90.01.06 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX087 | 6.90.01.07 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX088 | 6.90.01.08 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX089 | 4.90.01.17 | No | cashflow_bucket | operacion | operacion |
| MX090 | 4.90.01.18 | No | cashflow_bucket | inversion | inversion |
| MX091 | 4.90.01.19 | No | cashflow_bucket | financiamiento | financiamiento |
| MX092 | 4.90.01.20 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX093 | 4.90.01.21 | No | cashflow_bucket | ajuste_no_monetario | ajuste_no_monetario |
| MX094 | 4.90.01.22 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX095 | 4.90.01.23 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX096 | 4.90.01.24 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX097 | 6.90.01.09 | No | cashflow_bucket | operacion | operacion |
| MX098 | 6.90.01.10 | No | cashflow_bucket | inversion | inversion |
| MX099 | 6.90.01.11 | No | cashflow_bucket | financiamiento | financiamiento |
| MX100 | 6.90.01.12 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX101 | 6.90.01.13 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| MX102 | 6.90.01.14 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX103 | 6.90.01.15 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX104 | 6.90.01.16 | Si | Ninguno | utilidad_neta | utilidad_neta |
| MX105 | 6.90.01.17 | No | cashflow_bucket | operacion | operacion |
| MX106 | 6.90.01.18 | No | cashflow_bucket | inversion | inversion |
| MX107 | 6.90.01.19 | No | cashflow_bucket | financiamiento | financiamiento |
| MX108 | 6.90.01.20 | No | cashflow_bucket, tags | conciliacion_caja | conciliacion_caja |
| MX109 | 6.90.01.21 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| MX110 | 6.90.01.22 | No | cashflow_bucket | sin_flujo | sin_flujo |
| MX111 | 6.90.01.23 | No | cashflow_bucket | cierre_sin_flujo | cierre_sin_flujo |
| MX112 | 6.90.01.24 | Si | Ninguno | utilidad_neta | utilidad_neta |
### L

| Caso | Codigo | Acepta ahora | Errores | Flujo documentado | Flujo resuelto |
|---|---|---|---|---|---|
| L1 | 1.1.05.90 | Si | Ninguno | operacion | operacion |
| L2 | 1.1.05.91 | No | allows_children | operacion | operacion |
| L3 | 1.1.05.92 | No | allows_children | operacion | operacion |
| L4 | 1.1.05.93 | No | allows_children | operacion | operacion |
| L5 | 1.1.05.94 | Si | Ninguno | operacion | operacion |
| L6 | 1.1.05.95 | No | allows_children | operacion | operacion |
| L7 | 1.1.05.96 | No | allows_children | operacion | operacion |
| L8 | 1.1.05.97 | No | allows_children | operacion | operacion |
### T

| Caso | Codigo | Acepta ahora | Errores | Flujo documentado | Flujo resuelto |
|---|---|---|---|---|---|
| T01A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | conciliacion_caja |
| T01B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T02A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | inversion |
| T02B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T03A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T03B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T04A | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | Automatico | operacion |
| T04B | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | utilidad_neta | utilidad_neta |
| T05A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T05B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T06A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T06B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T07A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T07B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T08A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T08B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T09A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | operacion |
| T09B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T10A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | financiamiento |
| T10B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T11A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | financiamiento |
| T11B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T12A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | financiamiento |
| T12B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T13A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | utilidad_neta |
| T13B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T14A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | utilidad_neta |
| T14B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T15A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | sin_flujo |
| T15B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T16A | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | Automatico | utilidad_neta |
| T16B | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | utilidad_neta | utilidad_neta |
| T17A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | financiamiento |
| T17B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T18A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | inversion |
| T18B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T19A | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | Automatico | sin_flujo |
| T19B | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | utilidad_neta | utilidad_neta |
| T20A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | inversion |
| T20B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T21A | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | Automatico | sin_flujo |
| T21B | 6.1.01.98 | No | cashflow_bucket, is_contra, tags | utilidad_neta | utilidad_neta |
| T22A | 6.1.01.98 | No | cashflow_bucket, tags | Automatico | inversion |
| T22B | 6.1.01.98 | No | cashflow_bucket, tags | utilidad_neta | utilidad_neta |
| T23A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T23B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T24A | 6.1.01.98 | No | is_contra, tags | Automatico | utilidad_neta |
| T24B | 6.1.01.98 | No | is_contra, tags | utilidad_neta | utilidad_neta |
| T25A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T25B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T26A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T26B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T27A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T27B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T28A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T28B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T29A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T29B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T30A | 6.1.01.98 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| T30B | 6.1.01.98 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| T31A | 6.1.01.98 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| T31B | 6.1.01.98 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| T32A | 6.1.01.98 | Si | Ninguno | ajuste_no_monetario | ajuste_no_monetario |
| T32B | 6.1.01.98 | No | cashflow_bucket | utilidad_neta | utilidad_neta |
| T33A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T33B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T34A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T34B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T35A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T35B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T36A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T36B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T37A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T37B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T38A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T38B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T39A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T39B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T40A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T40B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T41A | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T41B | 6.1.01.98 | Si | Ninguno | utilidad_neta | utilidad_neta |
| T42A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T42B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T43A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T43B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
| T44A | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| T44B | 6.1.01.98 | No | tags | utilidad_neta | utilidad_neta |
### E

| Caso | Codigo | Acepta ahora | Errores | Flujo documentado | Flujo resuelto |
|---|---|---|---|---|---|
| E01 | vacio | No | code | Automatico | Sin resolver |
| E02 | 7.1.01 | No | code | Automatico | Sin resolver |
| E03 | 1.A.01 | No | code | Automatico | Sin resolver |
| E04 | 1.1.100 | No | code | Automatico | Sin resolver |
| E05 | 1.1.03 | No | code | Automatico | Sin resolver |
| E06 | 1.1.99.01 | No | code | Automatico | operacion |
| E07 | 6.1.01.98 | No | name | Automatico | Sin resolver |
| E08 | 1.1.05.04 | No | cashflow_bucket, report_bucket | Automatico | Sin resolver |
| E09 | 6.1.01.98 | No | nature | Automatico | utilidad_neta |
| E10 | 6.1.01.98 | No | allows_children, balance_scope | Automatico | utilidad_neta |
| E11 | 6.1.01.98 | No | cashflow_bucket | desconocido | desconocido |
| E12 | 6.1.01.98 | No | tags | Automatico | utilidad_neta |
| E13 | 6.1.01.98 | No | is_contra | Automatico | utilidad_neta |
| E14 | 6.1.01.98 | No | is_group | Automatico | utilidad_neta |

## Propuestas A

| Caso | Padre | Codigo | Comparacion | Motivo |
|---|---|---|---|---|
| A001 | 1 | 1.4 | Coincide |  |
| A002 | 1.1 | 1.1.14 | Coincide |  |
| A003 | 1.1.01 | 1.1.01.04 | Coincide |  |
| A004 | 1.1.01.01 | 1.1.01.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A005 | 1.1.01.02 | 1.1.01.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A006 | 1.1.01.03 | 1.1.01.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A007 | 1.1.02 | 1.1.02.05 | Coincide |  |
| A008 | 1.1.02.01 | 1.1.02.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A009 | 1.1.02.02 | 1.1.02.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A010 | 1.1.02.03 | 1.1.02.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A011 | 1.1.02.04 | 1.1.02.04.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A012 | 1.1.03 | 1.1.03.01 | Coincide |  |
| A013 | 1.1.04 | 1.1.04.04 | Coincide |  |
| A014 | 1.1.04.01 | 1.1.04.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A015 | 1.1.04.02 | 1.1.04.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A016 | 1.1.04.03 | 1.1.04.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A017 | 1.1.05 | 1.1.05.04 | Coincide |  |
| A018 | 1.1.05.01 | 1.1.05.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A019 | 1.1.05.02 | 1.1.05.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A020 | 1.1.05.03 | 1.1.05.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A021 | 1.1.06 | 1.1.06.01 | Coincide |  |
| A022 | 1.1.07 | 1.1.07.01 | Coincide |  |
| A023 | 1.1.08 | 1.1.08.01 | Coincide |  |
| A024 | 1.1.09 | 1.1.09.01 | Coincide |  |
| A025 | 1.1.10 | 1.1.10.01 | Coincide |  |
| A026 | 1.1.11 | 1.1.11.04 | Coincide |  |
| A027 | 1.1.11.01 | 1.1.11.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A028 | 1.1.11.02 | 1.1.11.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A029 | 1.1.11.03 | 1.1.11.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A030 | 1.1.12 | 1.1.12.04 | Coincide |  |
| A031 | 1.2 | 1.2.15 | Coincide |  |
| A032 | 1.2.01 | 1.2.01.01 | Coincide |  |
| A033 | 1.2.02 | 1.2.02.01 | Coincide |  |
| A034 | 1.2.03 | 1.2.03.01 | Coincide |  |
| A035 | 1.2.04 | 1.2.04.03 | Coincide |  |
| A036 | 1.2.04.01 | 1.2.04.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A037 | 1.2.04.02 | 1.2.04.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A038 | 1.2.05 | 1.2.05.01 | Coincide |  |
| A039 | 1.2.06 | 1.2.06.01 | Coincide |  |
| A040 | 1.2.07 | 1.2.07.01 | Coincide |  |
| A041 | 1.2.08 | 1.2.08.01 | Coincide |  |
| A042 | 1.2.09 | 1.2.09.01 | Coincide |  |
| A043 | 1.2.10 | 1.2.10.01 | Coincide |  |
| A044 | 1.2.11 | 1.2.11.07 | Coincide |  |
| A045 | 1.2.11.01 | 1.2.11.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A046 | 1.2.11.02 | 1.2.11.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A047 | 1.2.11.03 | 1.2.11.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A048 | 1.2.11.04 | 1.2.11.04.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A049 | 1.2.11.05 | 1.2.11.05.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A050 | 1.2.12 | 1.2.12.01 | Coincide |  |
| A051 | 1.2.13 | 1.2.13.01 | Coincide |  |
| A052 | 1.3 | 1.3.04 | Coincide |  |
| A053 | 1.3.01 | 1.3.01.01 | Coincide |  |
| A054 | 1.3.02 | 1.3.02.01 | Coincide |  |
| A055 | 1.3.03 | 1.3.03.01 | Coincide |  |
| A056 | 2 | 2.3 | Coincide |  |
| A057 | 2.1 | 2.1.14 | Coincide |  |
| A058 | 2.1.01 | 2.1.01.01 | Coincide |  |
| A059 | 2.1.02 | 2.1.02.04 | Coincide |  |
| A060 | 2.1.02.01 | 2.1.02.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A061 | 2.1.02.02 | 2.1.02.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A062 | 2.1.02.03 | 2.1.02.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A063 | 2.1.03 | 2.1.03.03 | Coincide |  |
| A064 | 2.1.03.01 | 2.1.03.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A065 | 2.1.03.02 | 2.1.03.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A066 | 2.1.04 | 2.1.04.05 | Coincide |  |
| A067 | 2.1.04.01 | 2.1.04.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A068 | 2.1.04.02 | 2.1.04.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A069 | 2.1.04.03 | 2.1.04.03.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A070 | 2.1.05 | 2.1.05.03 | Coincide |  |
| A071 | 2.1.05.01 | 2.1.05.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A072 | 2.1.05.02 | 2.1.05.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A073 | 2.1.06 | 2.1.06.02 | Coincide |  |
| A074 | 2.1.06.01 | 2.1.06.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A075 | 2.1.07 | 2.1.07.01 | Coincide |  |
| A076 | 2.1.08 | 2.1.08.02 | Coincide |  |
| A077 | 2.1.08.01 | 2.1.08.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A078 | 2.1.09 | 2.1.09.01 | Coincide |  |
| A079 | 2.1.10 | 2.1.10.01 | Coincide |  |
| A080 | 2.2 | 2.2.05 | Coincide |  |
| A081 | 2.2.01 | 2.2.01.01 | Coincide |  |
| A082 | 2.2.02 | 2.2.02.01 | Coincide |  |
| A083 | 2.2.03 | 2.2.03.01 | Coincide |  |
| A084 | 2.2.04 | 2.2.04.01 | Coincide |  |
| A085 | 3 | 3.5 | Coincide |  |
| A086 | 3.1 | 3.1.06 | Coincide |  |
| A087 | 3.1.01 | 3.1.01.01 | Coincide |  |
| A088 | 3.1.05 | 3.1.05.03 | Coincide |  |
| A089 | 3.1.05.01 | 3.1.05.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A090 | 3.1.05.02 | 3.1.05.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A091 | 3.2 | 3.2.02 | Coincide |  |
| A092 | 3.2.01 | 3.2.01.01 | Coincide |  |
| A093 | 3.3 | 3.3.01 | Coincide |  |
| A094 | 3.4 | 3.4.03 | Coincide |  |
| A095 | 3.4.01 | 3.4.01.03 | Coincide |  |
| A096 | 3.4.01.01 | 3.4.01.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A097 | 3.4.01.02 | 3.4.01.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A098 | 3.4.02 | 3.4.02.01 | Coincide |  |
| A099 | 4 | 4.5 | Coincide |  |
| A100 | 4.1 | 4.1.08 | Coincide |  |
| A101 | 4.1.01 | 4.1.01.01 | Coincide |  |
| A102 | 4.1.02 | 4.1.02.01 | Coincide |  |
| A103 | 4.1.03 | 4.1.03.01 | Coincide |  |
| A104 | 4.1.04 | 4.1.04.01 | Coincide |  |
| A105 | 4.1.05 | 4.1.05.01 | Coincide |  |
| A106 | 4.1.06 | 4.1.06.01 | Coincide |  |
| A107 | 4.1.07 | 4.1.07.01 | Coincide |  |
| A108 | 4.2 | 4.2.05 | Coincide |  |
| A109 | 4.2.01 | 4.2.01.01 | Coincide |  |
| A110 | 4.2.02 | 4.2.02.01 | Coincide |  |
| A111 | 4.2.03 | 4.2.03.01 | Coincide |  |
| A112 | 4.2.04 | 4.2.04.01 | Coincide |  |
| A113 | 4.3 | 4.3.05 | Coincide |  |
| A114 | 4.3.01 | 4.3.01.01 | Coincide |  |
| A115 | 4.3.02 | 4.3.02.01 | Coincide |  |
| A116 | 4.3.03 | 4.3.03.01 | Coincide |  |
| A117 | 4.3.04 | 4.3.04.01 | Coincide |  |
| A118 | 4.4 | 4.4.03 | Coincide |  |
| A119 | 4.4.01 | 4.4.01.01 | Coincide |  |
| A120 | 4.4.02 | 4.4.02.01 | Coincide |  |
| A121 | 5 | 5.5 | Coincide |  |
| A122 | 5.1 | 5.1.08 | Coincide |  |
| A123 | 5.1.01 | 5.1.01.01 | Coincide |  |
| A124 | 5.1.02 | 5.1.02.01 | Coincide |  |
| A125 | 5.1.03 | 5.1.03.01 | Coincide |  |
| A126 | 5.1.04 | 5.1.04.01 | Coincide |  |
| A127 | 5.1.05 | 5.1.05.01 | Coincide |  |
| A128 | 5.1.06 | 5.1.06.01 | Coincide |  |
| A129 | 5.1.07 | 5.1.07.01 | Coincide |  |
| A130 | 5.2 | 5.2.04 | Coincide |  |
| A131 | 5.2.01 | 5.2.01.03 | Coincide |  |
| A132 | 5.2.01.01 | 5.2.01.01.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A133 | 5.2.01.02 | 5.2.01.02.01 | Coincide | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| A134 | 5.2.02 | 5.2.02.01 | Coincide |  |
| A135 | 5.2.03 | 5.2.03.01 | Coincide |  |
| A136 | 5.3 | 5.3.11 | Coincide |  |
| A137 | 5.3.01 | 5.3.01.01 | Coincide |  |
| A138 | 5.3.02 | 5.3.02.01 | Coincide |  |
| A139 | 5.3.03 | 5.3.03.01 | Coincide |  |
| A140 | 5.3.04 | 5.3.04.01 | Coincide |  |
| A141 | 5.3.05 | 5.3.05.01 | Coincide |  |
| A142 | 5.3.06 | 5.3.06.01 | Coincide |  |
| A143 | 5.3.07 | 5.3.07.01 | Coincide |  |
| A144 | 5.3.08 | 5.3.08.01 | Coincide |  |
| A145 | 5.3.09 | 5.3.09.01 | Coincide |  |
| A146 | 5.3.10 | 5.3.10.01 | Coincide |  |
| A147 | 5.4 | 5.4.04 | Coincide |  |
| A148 | 5.4.01 | 5.4.01.01 | Coincide |  |
| A149 | 5.4.02 | 5.4.02.01 | Coincide |  |
| A150 | 5.4.03 | 5.4.03.01 | Coincide |  |
| A151 | 6 | 6.8 | Coincide |  |
| A152 | 6.1 | 6.1.15 | Coincide |  |
| A153 | 6.1.01 | 6.1.01.01 | Coincide |  |
| A154 | 6.1.02 | 6.1.02.01 | Coincide |  |
| A155 | 6.1.03 | 6.1.03.01 | Coincide |  |
| A156 | 6.1.04 | 6.1.04.01 | Coincide |  |
| A157 | 6.1.05 | 6.1.05.01 | Coincide |  |
| A158 | 6.1.06 | 6.1.06.01 | Coincide |  |
| A159 | 6.1.07 | 6.1.07.01 | Coincide |  |
| A160 | 6.1.08 | 6.1.08.01 | Coincide |  |
| A161 | 6.1.09 | 6.1.09.01 | Coincide |  |
| A162 | 6.1.10 | 6.1.10.01 | Coincide |  |
| A163 | 6.1.11 | 6.1.11.01 | Coincide |  |
| A164 | 6.1.12 | 6.1.12.01 | Coincide |  |
| A165 | 6.1.13 | 6.1.13.01 | Coincide |  |
| A166 | 6.2 | 6.2.08 | Coincide |  |
| A167 | 6.2.01 | 6.2.01.01 | Coincide |  |
| A168 | 6.2.02 | 6.2.02.01 | Coincide |  |
| A169 | 6.2.03 | 6.2.03.01 | Coincide |  |
| A170 | 6.2.04 | 6.2.04.01 | Coincide |  |
| A171 | 6.2.05 | 6.2.05.01 | Coincide |  |
| A172 | 6.2.06 | 6.2.06.01 | Coincide |  |
| A173 | 6.3 | 6.3.04 | Coincide |  |
| A174 | 6.3.01 | 6.3.01.01 | Coincide |  |
| A175 | 6.3.02 | 6.3.02.01 | Coincide |  |
| A176 | 6.3.03 | 6.3.03.01 | Coincide |  |
| A177 | 6.4 | 6.4.05 | Coincide |  |
| A178 | 6.4.01 | 6.4.01.01 | Coincide |  |
| A179 | 6.4.02 | 6.4.02.01 | Coincide |  |
| A180 | 6.4.03 | 6.4.03.01 | Coincide |  |
| A181 | 6.4.04 | 6.4.04.01 | Coincide |  |
| A182 | 6.5 | 6.5.04 | Coincide |  |
| A183 | 6.5.01 | 6.5.01.01 | Coincide |  |
| A184 | 6.5.02 | 6.5.02.01 | Coincide |  |
| A185 | 6.5.03 | 6.5.03.01 | Coincide |  |
| A186 | 6.6 | 6.6.05 | Coincide |  |
| A187 | 6.6.01 | 6.6.01.01 | Coincide |  |
| A188 | 6.6.02 | 6.6.02.01 | Coincide |  |
| A189 | 6.6.03 | 6.6.03.01 | Coincide |  |
| A190 | 6.6.04 | 6.6.04.01 | Coincide |  |
| A191 | 6.7 | 6.7.02 | Coincide |  |
| A192 | 6.7.01 | 6.7.01.01 | Coincide |  |

## Resultados numericos F

Cada lista contiene: utilidad neta, Operacion, Inversion, Financiamiento y diferencia de conciliacion. Los ajustes de ficha se prueban primero con el validador. Para mostrar la diferencia entre un dato permitido y una entrada forzada, el motor se ejecuta tambien con los ajustes crudos del documento aunque el validador los rechace.

| Caso | Documento | Motor actual | Coincide | Control de la ficha |
|---|---|---|---|---|
| F01 | ["0.00", "-200.00", "0", "0", "0.00"] | ["0.00", "-200.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F02 | ["0.00", "0.00", "0", "0", "0.00"] | ["0.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F03 | ["0.00", "-200.00", "0", "0", "0.00"] | ["0.00", "-200.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F04 | ["0.00", "200.00", "0", "0", "0.00"] | ["0.00", "200.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F05 | ["0.00", "0.00", "-300", "0", "0.00"] | ["0.00", "0.00", "-300", "0", "0.00"] | Si | Sin rechazo |
| F06 | ["0.00", "0.00", "0", "500", "0.00"] | ["0.00", "0.00", "0", "500", "0.00"] | Si | Sin rechazo |
| F07 | ["0.00", "0.00", "0", "-200", "0.00"] | ["0.00", "0.00", "0", "-200", "0.00"] | Si | Sin rechazo |
| F08 | ["0.00", "0.00", "0", "400", "0.00"] | ["0.00", "0.00", "0", "400", "0.00"] | Si | Sin rechazo |
| F09 | ["225.00", "300.00", "0", "0", "0.00"] | ["225.00", "300.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F10 | ["225.00", "0.00", "0", "0", "0.00"] | ["225.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F11 | ["-100.00", "-100.00", "0", "0", "0.00"] | ["-100.00", "-100.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F12 | ["-100.00", "0.00", "0", "0", "0.00"] | ["-100.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F13 | ["-100.00", "0.00", "0", "0", "0.00"] | ["-100.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F14 | ["0.00", "0.00", "0", "0", "0.00"] | ["0.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F15 | ["0.00", "0.00", "0", "-100", "0.00"] | ["0.00", "0.00", "0", "-100", "0.00"] | Si | Sin rechazo |
| F16 | ["0.00", "0.00", "0", "0", "0.00"] | ["0.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F17 | ["0.00", "0.00", "0", "0", "0.00"] | ["0.00", "0.00", "0", "0", "0.00"] | Si | Sin rechazo |
| F18 | ["-100.00", "-100.00", "0", "100", "100.00"] | ["-100.00", "-100.00", "0", "100", "100.00"] | Si | El tratamiento de flujo financiamiento no es compatible con el rubro gasto_operativo. |
| F19 | ["0.00", "0.00", "0", "0", "300.00"] | ["0.00", "0.00", "0", "0", "300.00"] | Si | La conciliacion de efectivo requiere la etiqueta caja para reconocer el dinero en los calculos. |
| F20 | ["0.00", "0.00", "0", "200", "0.00"] | ["0.00", "0.00", "0", "200", "0.00"] | Si | Sin rechazo |
| F21 | ["0.00", "0.00", "0", "400", "0.00"] | ["0.00", "0.00", "0", "400", "0.00"] | Si | Sin rechazo |

## Limites de la conclusion

F18 y F19 deben rechazarse al editar la ficha: un gasto no se convierte en Financiamiento y una cuenta de conciliacion no puede perder la etiqueta caja. El motor puro se somete tambien a los datos forzados para conservar la evidencia del problema que provocarian. F20 tiene un resultado actualizado correcto: Financiamiento 200 y diferencia cero.

Coincidir con un caso artificial tampoco certifica su clasificacion contable. El caso P31 sigue midiendo una limitacion conocida: el sistema no interpreta el significado del nombre para descubrir que un gasto fue colocado bajo inventarios.
