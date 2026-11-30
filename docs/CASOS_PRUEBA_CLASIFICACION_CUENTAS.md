# Casos de prueba de clasificacion de cuentas — version vigente

<!-- account-cases:v2 -->

Este documento contiene **480 casos**: 45 de formulario, 112 cruces financieros, 8 de tipo y alcance, 88 variantes de etiquetas, 14 errores, 192 consultas de propuesta y 21 casos numericos. Ademas se prueban 172,032 combinaciones de controles. Las expectativas corresponden al catalogo corregido v2.0 aplicado a los seeds y a las reglas actuales.

## 1. Como interpretar el resultado

- **Acepta:** la entrada puede guardarse con los datos indicados. No certifica su significado economico.
- **Bloquea / rechaza:** el resultado esperado de una prueba negativa; el rechazo correcto hace pasar la prueba.
- **Consulta valida:** la vista previa reconoce el codigo; eso no significa que pueda crearse una cuenta con saldo en ese nivel.
- **Pendiente de revision:** hay campos o condiciones que revisar; no equivale a mapeo confirmado.

Los codigos incompletos de algunos casos P son intencionales y ahora se esperan bloqueados. Cada uno incluye como corregirlo. MX, T y los errores avanzados usan codigos validos para no ocultar la validacion financiera con un error de formato.

## 2. Aislamiento y ejecucion

Cada caso parte del catalogo inicial, sin cuentas creadas por otros casos. No acumule variantes con el mismo codigo. Duplicar un escenario no aisla el catalogo compartido. El verificador usa SQLite temporal y revierte cada alta; no modifica PostgreSQL ni los datos del usuario.

```powershell
.\.venv\Scripts\python.exe scripts/verify_documented_accounts.py --full
```

El comando actualiza [el informe de resultados](RESULTADOS_CASOS_CLASIFICACION.md) y su JSON. Devuelve un codigo de error si una expectativa no coincide. Las pruebas automaticas de regresion estan en `backend/tests/test_documented_account_cases.py`. PostgreSQL y navegador se verifican aparte.

## 3. Cuarenta y cinco casos del formulario

### P01. Inventario con herencia de familia

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.1.05.04 |
| Nombre | [PRUEBA] Inventario de accesorios |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.1.05.04 | Activos circulantes | Operación | deudora | No | Cuenta específica | inventario | No aplica |

### P02. Préstamo a corto plazo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.08.02 |
| Nombre | [PRUEBA] Préstamo de prueba |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.1.08.02 | Pasivos circulantes | Financiamiento | acreedora | No | Cuenta específica | deuda | No aplica |

### P03. Cuenta por pagar sin elegir concepto

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.02.04 |
| Nombre | [PRUEBA] Obligación nueva |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Pasivos circulantes | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.

**Como corregirlo:**

- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.

### P04. Cuenta por pagar como proveedores

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.02.04 |
| Nombre | [PRUEBA] Proveedores |
| Rubro | Automático |
| Tratamiento de flujo | Operación |
| Etiquetas | proveedores |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.1.02.04 | Pasivos circulantes | Operación | acreedora | No | Cuenta específica | proveedores | No aplica |

### P05. Cuenta por pagar como dividendos

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.02.04 |
| Nombre | [PRUEBA] Dividendos por pagar |
| Rubro | Automático |
| Tratamiento de flujo | Financiamiento |
| Etiquetas | dividendos_por_pagar |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.1.02.04 | Pasivos circulantes | Financiamiento | acreedora | No | Cuenta específica | dividendos_por_pagar | No aplica |

### P06. Activo no corriente sin elegir rubro

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.14 |
| Nombre | [PRUEBA] Activo nuevo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible.
- Las cuentas de 1.2 usan mas de un rubro (Activos fijos, Otros activos): elija el rubro de la cuenta nueva.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- El codigo esta reservado por su historial. Use el siguiente sugerido: 1.2.15.
- Elija el rubro de la cuenta entre las opciones permitidas para su raiz.

### P07. Activo no corriente como equipo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.14 |
| Nombre | [PRUEBA] Equipo de trabajo |
| Rubro | Activos fijos |
| Tratamiento de flujo | Inversión |
| Etiquetas | activo_fijo_bruto |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- El codigo esta reservado por su historial. Use el siguiente sugerido: 1.2.15.

### P08. Activo no corriente como intangible

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.14 |
| Nombre | [PRUEBA] Licencia de software |
| Rubro | Otros activos |
| Tratamiento de flujo | Inversión |
| Etiquetas | intangibles_brutos |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- El codigo 1.2.14 esta reservado por su historial. Use el siguiente codigo disponible.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- El codigo esta reservado por su historial. Use el siguiente sugerido: 1.2.15.

### P09. Nombre de depreciación sin ajustar flujo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.14 |
| Nombre | [PRUEBA] Depreciación de mobiliario |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- El codigo 6.1.14 esta reservado por su historial. Use el siguiente codigo disponible.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- El codigo esta reservado por su historial. Use el siguiente sugerido: 6.1.15.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.

### P10. Depreciación con flujo y etiqueta explícitos

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.14 |
| Nombre | [PRUEBA] Depreciación de mobiliario |
| Rubro | Automático |
| Tratamiento de flujo | Ajuste no monetario |
| Etiquetas | depreciacion |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- El codigo 6.1.14 esta reservado por su historial. Use el siguiente codigo disponible.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- El codigo esta reservado por su historial. Use el siguiente sugerido: 6.1.15.

### P11. Etiqueta depreciación sin flujo explícito

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | depreciacion |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P12. Etiqueta depreciación con flujo explícito de utilidad

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | depreciacion |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- La etiqueta depreciacion requiere un tratamiento de flujo compatible: ajuste_no_monetario.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Con un codigo valido, depreciacion y depreciacion_amortizacion requieren Ajuste no monetario; un flujo explicito de utilidad neta incompatible se rechaza.

### P13. Etiqueta combinada con codigo incompleto

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | depreciacion_amortizacion |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Con un codigo valido, depreciacion y depreciacion_amortizacion requieren Ajuste no monetario; un flujo explicito de utilidad neta incompatible se rechaza.

### P14. Ingresos mixtos sin elegir rubro

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.3.05 |
| Nombre | [PRUEBA] Nuevo ingreso |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Las cuentas de 4.3 usan mas de un rubro (Ingresos no operativos, Ingresos operativos): elija el rubro de la cuenta nueva.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Elija el rubro de la cuenta entre las opciones permitidas para su raiz.

### P15. Ingreso operativo elegido

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.3.05 |
| Nombre | [PRUEBA] Servicio recurrente |
| Rubro | Ingresos operativos |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | ventas_brutas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P16. Ingreso no operativo elegido

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.3.05 |
| Nombre | [PRUEBA] Ingreso financiero |
| Rubro | Ingresos no operativos |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | ingreso_financiero |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P17. Ventas mixtas sin elegir rubro

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.4.03 |
| Nombre | [PRUEBA] Venta o devolución |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Las cuentas de 4.4 usan mas de un rubro (Devoluciones y descuentos, Ingresos operativos): elija el rubro de la cuenta nueva.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Elija el rubro de la cuenta entre las opciones permitidas para su raiz.

### P18. Devolución sin marcar contracuenta

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.4.03 |
| Nombre | [PRUEBA] Devolución |
| Rubro | Devoluciones y descuentos |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | devoluciones |
| Contracuenta | No |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- La etiqueta correctora requiere marcar contracuenta y revisar su naturaleza.
- Las devoluciones y descuentos sobre ventas son contracuentas de ingresos.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Revise la casilla de contracuenta y su naturaleza; devoluciones sobre ventas son contracuentas.

### P19. Devolución con contracuenta

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 4.4.03 |
| Nombre | [PRUEBA] Devolución |
| Rubro | Devoluciones y descuentos |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | devoluciones |
| Contracuenta | Sí |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P20. Gastos fiscales mixtos sin rubro

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.4.05 |
| Nombre | [PRUEBA] Nuevo gasto fiscal |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Las cuentas de 6.4 usan mas de un rubro (Gastos y pérdidas no operativos, Gastos de operación, Impuesto sobre la renta): elija el rubro de la cuenta nueva.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Elija el rubro de la cuenta entre las opciones permitidas para su raiz.

### P21. Otra multa no operativa

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.4.05 |
| Nombre | [PRUEBA] Multa de prueba |
| Rubro | Gastos y pérdidas no operativos |
| Tratamiento de flujo | Integra la utilidad neta |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P22. Subcuenta de padre general

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 3.2.02 |
| Nombre | [PRUEBA] Aporte adicional |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Capital contable | Financiamiento | acreedora | No | capital_adicional |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P23. Subcuenta de específico sin convertirlo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.13.01 |
| Nombre | [PRUEBA] Detalle de maquinaria |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Activos fijos | Inversión | deudora | No | activo_fijo_bruto |

**Motivos de bloqueo esperados:**

- 1.2.13 es una cuenta especifica y no admite subcuentas. Puede convertirla en cuenta general, que conserva su saldo directo y admite subcuentas, marcando la opcion correspondiente; no se crean subcuentas innecesarias solo para poder capturar un saldo.

**Como corregirlo:**

- Marque Permitir subcuentas en 1.2.13. La conversion conserva su saldo directo.

### P24. Subcuenta de específico convirtiéndolo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.13.01 |
| Nombre | [PRUEBA] Detalle de maquinaria |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | Marcar la conversión del padre a general |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.2.13.01 | Activos fijos | Inversión | deudora | No | Cuenta específica | activo_fijo_bruto | No aplica |

### P25. Cuenta general con alcance propio

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | Sí |
| Alcance | El saldo general no incluye las subcuentas |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Una cuenta de cuatro segmentos es el ultimo nivel y no puede ser un nuevo padre. Use un agrupador de tres segmentos, o habilite subcuentas en una cuenta historica intermedia.

### P26. Cuenta general con alcance incluye_subcuentas

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | Sí |
| Alcance | El saldo general ya incluye las subcuentas |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Una cuenta de cuatro segmentos es el ultimo nivel y no puede ser un nuevo padre. Use un agrupador de tres segmentos, o habilite subcuentas en una cuenta historica intermedia.

### P27. Cuenta general con alcance indeterminado

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | Sí |
| Alcance | Alcance del saldo general sin determinar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Una cuenta de cuatro segmentos es el ultimo nivel y no puede ser un nuevo padre. Use un agrupador de tres segmentos, o habilite subcuentas en una cuenta historica intermedia.

### P28. Cuenta general sin indicar alcance

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | Sí |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Una cuenta de cuatro segmentos es el ultimo nivel y no puede ser un nuevo padre. Use un agrupador de tres segmentos, o habilite subcuentas en una cuenta historica intermedia.

### P29. Contracuenta heredada de familia

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.11.06 |
| Nombre | [PRUEBA] Nueva acumulada |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | Si | Sin etiquetas |

**Motivos de bloqueo esperados:**

- El codigo 1.2.11.06 esta reservado por su historial. Use el siguiente codigo disponible.
- Las cuentas de 1.2.11 usan mas de un rubro (Activos fijos, Otros activos): elija el rubro de la cuenta nueva.

**Como corregirlo:**

- El codigo esta reservado por su historial. Use el siguiente sugerido: 1.2.11.07.
- Elija el rubro de la cuenta entre las opciones permitidas para su raiz.

### P30. Depreciación acumulada con ajustes explícitos

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.2.11.06 |
| Nombre | [PRUEBA] Depreciación acumulada |
| Rubro | Activos fijos |
| Tratamiento de flujo | Sin flujo propio |
| Etiquetas | depreciacion_acumulada |
| Contracuenta | Sí |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Por elegir | Por completar | acreedora | Si | Sin etiquetas |

**Motivos de bloqueo esperados:**

- El codigo 1.2.11.06 esta reservado por su historial. Use el siguiente codigo disponible.

**Como corregirlo:**

- El codigo esta reservado por su historial. Use el siguiente sugerido: 1.2.11.07.

### P31. Nombre de gasto debajo de inventarios — limitacion conocida — limitacion conocida

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.1.05.04 |
| Nombre | [PRUEBA] Gasto de electricidad |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.1.05.04 | Activos circulantes | Operación | deudora | No | Cuenta específica | inventario | No aplica |

La aceptacion demuestra una limitacion, no una clasificacion contable correcta: el nombre Gasto de electricidad no cambia la ubicacion elegida en Inventarios. Seleccione una cuenta principal de Gastos para ese concepto. No se analiza el significado del nombre.

### P32. Formato normalizado

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.1.5.4 |
| Nombre | [PRUEBA] Inventario normalizado |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.1.05.04 | Activos circulantes | Operación | deudora | No | Cuenta específica | inventario | No aplica |

### P33. Retenciones: siguiente código bajo el padre corregido

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.03.03 |
| Nombre | [PRUEBA] Otra retención |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.1.03.03 | Pasivos circulantes | Operación | acreedora | No | Cuenta específica | acumulados | No aplica |

### P34. Código liberado por migración

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 2.1.04.04 |
| Nombre | [PRUEBA] Nueva cuota CSS |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Pasivos circulantes | Operación | acreedora | No | acumulados |

**Motivos de bloqueo esperados:**

- El codigo 2.1.04.04 esta reservado por su historial. Use el siguiente codigo disponible.

**Como corregirlo:**

- El codigo esta reservado por su historial. Use el siguiente sugerido: 2.1.04.05.

### P35. Subcuenta de cuenta condicional

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.3.01.01 |
| Nombre | [PRUEBA] Gasto previo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | Marcar la conversión del padre a general |

**Resultado observado: acepta en validacion.**

| Codigo resuelto | Rubro final | Flujo final | Naturaleza | Contracuenta | Tipo | Etiquetas | Alcance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1.3.01.01 | Otros activos | Operación | deudora | No | Cuenta específica | Sin etiquetas | No aplica |

### P36. Servicios básicos tras agregar etiquetas

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.5.04 |
| Nombre | [PRUEBA] Servicio adicional |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Integra la utilidad neta | deudora | No | servicios |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P37. Costo indirecto tras agregar etiquetas

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 5.3.11 |
| Nombre | [PRUEBA] Costo tecnológico adicional |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Costo de ventas | Por completar | deudora | No | costos_indirectos |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.

### P38. Nueva mano de obra de implementación

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 5.2.04 |
| Nombre | [PRUEBA] Mano de obra adicional |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P39. Nueva pérdida no operativa con nombre corregido

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.7.02 |
| Nombre | [PRUEBA] Otra pérdida no operativa |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | perdidas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P40. Sin flujo explícito: inventario primero

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | inventario, deuda |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- La etiqueta deuda no es compatible con el rubro gasto_operativo.
- La etiqueta inventario no es compatible con el rubro gasto_operativo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Quite las etiquetas incompatibles o separe los conceptos en cuentas distintas; el orden de seleccion no hace que una etiqueta incorrecta prevalezca.

### P41. Sin flujo explícito: deuda primero

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | deuda, inventario |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.
- La etiqueta deuda no es compatible con el rubro gasto_operativo.
- La etiqueta inventario no es compatible con el rubro gasto_operativo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Quite las etiquetas incompatibles o separe los conceptos en cuentas distintas; el orden de seleccion no hace que una etiqueta incorrecta prevalezca.

### P42. Reserva nueva sin ajustar flujo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 3.3.01 |
| Nombre | [PRUEBA] Otra reserva |
| Rubro | Automático |
| Tratamiento de flujo | Automático; no enviar un flujo explícito |
| Etiquetas | Automáticas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | Marcar la conversión del padre a general |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Capital contable | Sin flujo propio | acreedora | No | reserva_legal |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P43. Reserva nueva con flujo sin movimiento

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 3.3.01 |
| Nombre | [PRUEBA] Otra reserva |
| Rubro | Automático |
| Tratamiento de flujo | Sin flujo propio |
| Etiquetas | reserva_legal |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | Marcar la conversión del padre a general |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Capital contable | Sin flujo propio | acreedora | No | reserva_legal |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.

### P44. Rubro activo con flujo de financiamiento forzado

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 1.1.05.04 |
| Nombre | [PRUEBA] Cruce artificial |
| Rubro | Activos circulantes |
| Tratamiento de flujo | Financiamiento |
| Etiquetas | Sin etiquetas |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Activos circulantes | Operación | deudora | No | inventario |

**Motivos de bloqueo esperados:**

- El tratamiento de flujo financiamiento no es compatible con el rubro activo_corriente.

**Como corregirlo:**

- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.

### P45. Cambiar rubro manteniendo un flujo explícito previo

| Dato | Qué escribir o seleccionar |
|---|---|
| Código | 6.1.90 |
| Nombre | [PRUEBA] Cuenta de ejemplo |
| Rubro | Gastos y pérdidas no operativos |
| Tratamiento de flujo | Ajuste no monetario |
| Etiquetas | intereses |
| Contracuenta | Automática |
| Cuenta general | No: específica por defecto |
| Alcance | No indicar |
| Permitir subcuentas en el padre | No marcar ninguna conversión |

**Resultado observado: bloquea en validacion.**

| Rubro de la vista previa | Flujo de la vista previa | Naturaleza propuesta | Contracuenta propuesta | Etiquetas propuestas |
| --- | --- | --- | --- | --- |
| Gastos de operación | Por completar | deudora | No | Sin etiquetas |

**Motivos de bloqueo esperados:**

- Toda cuenta nueva requiere cuatro segmentos. Las cuentas existentes de menos niveles se seleccionan del catalogo.
- La etiqueta intereses requiere un tratamiento de flujo compatible: utilidad_neta.

**Como corregirlo:**

- Para una cuenta nueva con saldo, elija una cuenta principal existente de tres segmentos o cree primero el agrupador correspondiente; despues use una subcuenta de cuatro segmentos. Las cuentas historicas cortas se seleccionan del catalogo, no se recrean.
- Indique un flujo compatible con el rubro y las etiquetas. En una familia mixta o con padre pendiente no se completa por una suposicion silenciosa.
- Para intereses utilice Integra la utilidad neta. La seleccion explicita tampoco elude la compatibilidad de la etiqueta intereses.

## 4. Los 112 cruces de rubro y flujo

Se crean exclusivamente en la base descartable los grupos `1.90` a `6.90` y las cuentas principales agrupadoras `1.90.01` a `6.90.01`. Todos son agrupadores sin saldo. El verificador prepara estos 12 padres dentro de un savepoint y despues los revierte. No son cuentas adicionales del catalogo real.

Use el codigo y los campos de cada fila con nombre [PRUEBA MXnnn]. Contracuenta se marca solo cuando la fila indica Si. Para Conciliacion de efectivo se envia la etiqueta caja; las demas filas llevan etiquetas vacias. Cada una tiene un codigo distinto. Se aceptan **31 cruces** y se rechazan **81**, segun compatibilidad de raiz, rubro, flujo, naturaleza y etiquetas. Una combinacion admitida sigue requiriendo un concepto economico adecuado.

| Caso | Codigo nuevo | Rubro a elegir | Flujo a elegir | Contracuenta | Etiquetas | Convertir padre | Resultado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MX001 | 1.90.01.01 | Activos circulantes | Operación | No | Sin etiquetas | No | Acepta |
| MX002 | 1.90.01.02 | Activos circulantes | Inversión | No | Sin etiquetas | No | Acepta |
| MX003 | 1.90.01.03 | Activos circulantes | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX004 | 1.90.01.04 | Activos circulantes | Conciliación de efectivo | No | caja | No | Acepta |
| MX005 | 1.90.01.05 | Activos circulantes | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX006 | 1.90.01.06 | Activos circulantes | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX007 | 1.90.01.07 | Activos circulantes | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX008 | 1.90.01.08 | Activos circulantes | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX009 | 1.90.01.09 | Activos fijos | Operación | No | Sin etiquetas | No | Rechaza |
| MX010 | 1.90.01.10 | Activos fijos | Inversión | No | Sin etiquetas | No | Acepta |
| MX011 | 1.90.01.11 | Activos fijos | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX012 | 1.90.01.12 | Activos fijos | Conciliación de efectivo | No | caja | No | Rechaza |
| MX013 | 1.90.01.13 | Activos fijos | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX014 | 1.90.01.14 | Activos fijos | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX015 | 1.90.01.15 | Activos fijos | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX016 | 1.90.01.16 | Activos fijos | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX017 | 1.90.01.17 | Otros activos | Operación | No | Sin etiquetas | No | Acepta |
| MX018 | 1.90.01.18 | Otros activos | Inversión | No | Sin etiquetas | No | Acepta |
| MX019 | 1.90.01.19 | Otros activos | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX020 | 1.90.01.20 | Otros activos | Conciliación de efectivo | No | caja | No | Rechaza |
| MX021 | 1.90.01.21 | Otros activos | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX022 | 1.90.01.22 | Otros activos | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX023 | 1.90.01.23 | Otros activos | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX024 | 1.90.01.24 | Otros activos | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX025 | 2.90.01.01 | Pasivos circulantes | Operación | No | Sin etiquetas | No | Acepta |
| MX026 | 2.90.01.02 | Pasivos circulantes | Inversión | No | Sin etiquetas | No | Rechaza |
| MX027 | 2.90.01.03 | Pasivos circulantes | Financiamiento | No | Sin etiquetas | No | Acepta |
| MX028 | 2.90.01.04 | Pasivos circulantes | Conciliación de efectivo | No | caja | No | Rechaza |
| MX029 | 2.90.01.05 | Pasivos circulantes | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX030 | 2.90.01.06 | Pasivos circulantes | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX031 | 2.90.01.07 | Pasivos circulantes | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX032 | 2.90.01.08 | Pasivos circulantes | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX033 | 2.90.01.09 | Pasivos a largo plazo | Operación | No | Sin etiquetas | No | Acepta |
| MX034 | 2.90.01.10 | Pasivos a largo plazo | Inversión | No | Sin etiquetas | No | Rechaza |
| MX035 | 2.90.01.11 | Pasivos a largo plazo | Financiamiento | No | Sin etiquetas | No | Acepta |
| MX036 | 2.90.01.12 | Pasivos a largo plazo | Conciliación de efectivo | No | caja | No | Rechaza |
| MX037 | 2.90.01.13 | Pasivos a largo plazo | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX038 | 2.90.01.14 | Pasivos a largo plazo | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX039 | 2.90.01.15 | Pasivos a largo plazo | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX040 | 2.90.01.16 | Pasivos a largo plazo | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX041 | 3.90.01.01 | Capital contable | Operación | No | Sin etiquetas | No | Rechaza |
| MX042 | 3.90.01.02 | Capital contable | Inversión | No | Sin etiquetas | No | Rechaza |
| MX043 | 3.90.01.03 | Capital contable | Financiamiento | No | Sin etiquetas | No | Acepta |
| MX044 | 3.90.01.04 | Capital contable | Conciliación de efectivo | No | caja | No | Rechaza |
| MX045 | 3.90.01.05 | Capital contable | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX046 | 3.90.01.06 | Capital contable | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX047 | 3.90.01.07 | Capital contable | Cierre sin flujo directo | No | Sin etiquetas | No | Acepta |
| MX048 | 3.90.01.08 | Capital contable | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX049 | 3.90.01.09 | Movimientos de cierre del patrimonio | Operación | No | Sin etiquetas | No | Rechaza |
| MX050 | 3.90.01.10 | Movimientos de cierre del patrimonio | Inversión | No | Sin etiquetas | No | Rechaza |
| MX051 | 3.90.01.11 | Movimientos de cierre del patrimonio | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX052 | 3.90.01.12 | Movimientos de cierre del patrimonio | Conciliación de efectivo | No | caja | No | Rechaza |
| MX053 | 3.90.01.13 | Movimientos de cierre del patrimonio | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX054 | 3.90.01.14 | Movimientos de cierre del patrimonio | Sin flujo propio | No | Sin etiquetas | No | Acepta |
| MX055 | 3.90.01.15 | Movimientos de cierre del patrimonio | Cierre sin flujo directo | No | Sin etiquetas | No | Acepta |
| MX056 | 3.90.01.16 | Movimientos de cierre del patrimonio | Integra la utilidad neta | No | Sin etiquetas | No | Rechaza |
| MX057 | 4.90.01.01 | Ingresos operativos | Operación | No | Sin etiquetas | No | Rechaza |
| MX058 | 4.90.01.02 | Ingresos operativos | Inversión | No | Sin etiquetas | No | Rechaza |
| MX059 | 4.90.01.03 | Ingresos operativos | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX060 | 4.90.01.04 | Ingresos operativos | Conciliación de efectivo | No | caja | No | Rechaza |
| MX061 | 4.90.01.05 | Ingresos operativos | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX062 | 4.90.01.06 | Ingresos operativos | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX063 | 4.90.01.07 | Ingresos operativos | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX064 | 4.90.01.08 | Ingresos operativos | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |
| MX065 | 4.90.01.09 | Devoluciones y descuentos | Operación | Si | Sin etiquetas | No | Rechaza |
| MX066 | 4.90.01.10 | Devoluciones y descuentos | Inversión | Si | Sin etiquetas | No | Rechaza |
| MX067 | 4.90.01.11 | Devoluciones y descuentos | Financiamiento | Si | Sin etiquetas | No | Rechaza |
| MX068 | 4.90.01.12 | Devoluciones y descuentos | Conciliación de efectivo | Si | caja | No | Rechaza |
| MX069 | 4.90.01.13 | Devoluciones y descuentos | Ajuste no monetario | Si | Sin etiquetas | No | Rechaza |
| MX070 | 4.90.01.14 | Devoluciones y descuentos | Sin flujo propio | Si | Sin etiquetas | No | Rechaza |
| MX071 | 4.90.01.15 | Devoluciones y descuentos | Cierre sin flujo directo | Si | Sin etiquetas | No | Rechaza |
| MX072 | 4.90.01.16 | Devoluciones y descuentos | Integra la utilidad neta | Si | Sin etiquetas | No | Acepta |
| MX073 | 5.90.01.01 | Costo de ventas | Operación | No | Sin etiquetas | No | Rechaza |
| MX074 | 5.90.01.02 | Costo de ventas | Inversión | No | Sin etiquetas | No | Rechaza |
| MX075 | 5.90.01.03 | Costo de ventas | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX076 | 5.90.01.04 | Costo de ventas | Conciliación de efectivo | No | caja | No | Rechaza |
| MX077 | 5.90.01.05 | Costo de ventas | Ajuste no monetario | No | Sin etiquetas | No | Acepta |
| MX078 | 5.90.01.06 | Costo de ventas | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX079 | 5.90.01.07 | Costo de ventas | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX080 | 5.90.01.08 | Costo de ventas | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |
| MX081 | 6.90.01.01 | Gastos de operación | Operación | No | Sin etiquetas | No | Rechaza |
| MX082 | 6.90.01.02 | Gastos de operación | Inversión | No | Sin etiquetas | No | Rechaza |
| MX083 | 6.90.01.03 | Gastos de operación | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX084 | 6.90.01.04 | Gastos de operación | Conciliación de efectivo | No | caja | No | Rechaza |
| MX085 | 6.90.01.05 | Gastos de operación | Ajuste no monetario | No | Sin etiquetas | No | Acepta |
| MX086 | 6.90.01.06 | Gastos de operación | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX087 | 6.90.01.07 | Gastos de operación | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX088 | 6.90.01.08 | Gastos de operación | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |
| MX089 | 4.90.01.17 | Ingresos no operativos | Operación | No | Sin etiquetas | No | Rechaza |
| MX090 | 4.90.01.18 | Ingresos no operativos | Inversión | No | Sin etiquetas | No | Rechaza |
| MX091 | 4.90.01.19 | Ingresos no operativos | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX092 | 4.90.01.20 | Ingresos no operativos | Conciliación de efectivo | No | caja | No | Rechaza |
| MX093 | 4.90.01.21 | Ingresos no operativos | Ajuste no monetario | No | Sin etiquetas | No | Rechaza |
| MX094 | 4.90.01.22 | Ingresos no operativos | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX095 | 4.90.01.23 | Ingresos no operativos | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX096 | 4.90.01.24 | Ingresos no operativos | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |
| MX097 | 6.90.01.09 | Gastos y pérdidas no operativos | Operación | No | Sin etiquetas | No | Rechaza |
| MX098 | 6.90.01.10 | Gastos y pérdidas no operativos | Inversión | No | Sin etiquetas | No | Rechaza |
| MX099 | 6.90.01.11 | Gastos y pérdidas no operativos | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX100 | 6.90.01.12 | Gastos y pérdidas no operativos | Conciliación de efectivo | No | caja | No | Rechaza |
| MX101 | 6.90.01.13 | Gastos y pérdidas no operativos | Ajuste no monetario | No | Sin etiquetas | No | Acepta |
| MX102 | 6.90.01.14 | Gastos y pérdidas no operativos | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX103 | 6.90.01.15 | Gastos y pérdidas no operativos | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX104 | 6.90.01.16 | Gastos y pérdidas no operativos | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |
| MX105 | 6.90.01.17 | Impuesto sobre la renta | Operación | No | Sin etiquetas | No | Rechaza |
| MX106 | 6.90.01.18 | Impuesto sobre la renta | Inversión | No | Sin etiquetas | No | Rechaza |
| MX107 | 6.90.01.19 | Impuesto sobre la renta | Financiamiento | No | Sin etiquetas | No | Rechaza |
| MX108 | 6.90.01.20 | Impuesto sobre la renta | Conciliación de efectivo | No | caja | No | Rechaza |
| MX109 | 6.90.01.21 | Impuesto sobre la renta | Ajuste no monetario | No | Sin etiquetas | No | Acepta |
| MX110 | 6.90.01.22 | Impuesto sobre la renta | Sin flujo propio | No | Sin etiquetas | No | Rechaza |
| MX111 | 6.90.01.23 | Impuesto sobre la renta | Cierre sin flujo directo | No | Sin etiquetas | No | Rechaza |
| MX112 | 6.90.01.24 | Impuesto sobre la renta | Integra la utilidad neta | No | Sin etiquetas | No | Acepta |

## 5. Ocho mezclas de contracuenta y tipo

Use Activos circulantes, Operacion y etiqueta inventario. Los codigos de cuatro segmentos son ultimo nivel: las seis variantes que intentan admitir hijos se rechazan. Las dos especificas se aceptan, con naturaleza coherente con la casilla. Un inventario corrector requiere soporte contable; esta tabla solo verifica permisos y naturaleza.

| Caso | Codigo | Contracuenta | Uso a elegir | Naturaleza propuesta | Alcance propuesto | Resultado |
| --- | --- | --- | --- | --- | --- | --- |
| L1 | 1.1.05.90 | No | Especifica | deudora | No aplica | Acepta |
| L2 | 1.1.05.91 | No | General: saldo propio | deudora | propio | Rechaza |
| L3 | 1.1.05.92 | No | General: incluye subcuentas | deudora | incluye_subcuentas | Rechaza |
| L4 | 1.1.05.93 | No | General: sin determinar | deudora | indeterminado | Rechaza |
| L5 | 1.1.05.94 | Si | Especifica | acreedora | No aplica | Acepta |
| L6 | 1.1.05.95 | Si | General: saldo propio | acreedora | propio | Rechaza |
| L7 | 1.1.05.96 | Si | General: incluye subcuentas | acreedora | incluye_subcuentas | Rechaza |
| L8 | 1.1.05.97 | Si | General: sin determinar | acreedora | indeterminado | Rechaza |

## 6. Las 44 etiquetas y las 88 variantes

Todas usan `6.1.01.98`, nombre [PRUEBA] Etiqueta, rubro Gastos de operacion, Contracuenta No y Permitir subcuentas en 6.1.01 marcado. Cada variante es independiente. A no envia flujo explicito; B envia Integra la utilidad neta. Se envia solamente la etiqueta indicada.

No se recomienda poner etiquetas de activos o pasivos en gastos: esos casos prueban que el servidor las rechace. No se guarda significa que la entrada se bloquea; un valor interno propuesto durante una validacion fallida no debe interpretarse como una ficha guardada.

| Caso | Unica etiqueta | A resultado | A flujo final | B resultado | B flujo final |
| --- | --- | --- | --- | --- | --- |
| T01 | caja | Rechaza | No se guarda | Rechaza | No se guarda |
| T02 | valores_negociables | Rechaza | No se guarda | Rechaza | No se guarda |
| T03 | cxc | Rechaza | No se guarda | Rechaza | No se guarda |
| T04 | contra_cxc | Rechaza | No se guarda | Rechaza | No se guarda |
| T05 | inventario | Rechaza | No se guarda | Rechaza | No se guarda |
| T06 | anticipos | Rechaza | No se guarda | Rechaza | No se guarda |
| T07 | proveedores | Rechaza | No se guarda | Rechaza | No se guarda |
| T08 | acumulados | Rechaza | No se guarda | Rechaza | No se guarda |
| T09 | isr_por_pagar | Rechaza | No se guarda | Rechaza | No se guarda |
| T10 | deuda | Rechaza | No se guarda | Rechaza | No se guarda |
| T11 | capital_comun | Rechaza | No se guarda | Rechaza | No se guarda |
| T12 | capital_adicional | Rechaza | No se guarda | Rechaza | No se guarda |
| T13 | retenidas | Rechaza | No se guarda | Rechaza | No se guarda |
| T14 | resultado_ejercicio | Rechaza | No se guarda | Rechaza | No se guarda |
| T15 | reserva_legal | Rechaza | No se guarda | Rechaza | No se guarda |
| T16 | dividendos_declarados | Rechaza | No se guarda | Rechaza | No se guarda |
| T17 | dividendos_por_pagar | Rechaza | No se guarda | Rechaza | No se guarda |
| T18 | activo_fijo_bruto | Rechaza | No se guarda | Rechaza | No se guarda |
| T19 | depreciacion_acumulada | Rechaza | No se guarda | Rechaza | No se guarda |
| T20 | intangibles_brutos | Rechaza | No se guarda | Rechaza | No se guarda |
| T21 | amortizacion_acumulada | Rechaza | No se guarda | Rechaza | No se guarda |
| T22 | inversion_largo | Rechaza | No se guarda | Rechaza | No se guarda |
| T23 | ventas_brutas | Rechaza | No se guarda | Rechaza | No se guarda |
| T24 | devoluciones | Rechaza | No se guarda | Rechaza | No se guarda |
| T25 | materiales | Rechaza | No se guarda | Rechaza | No se guarda |
| T26 | mano_obra | Rechaza | No se guarda | Rechaza | No se guarda |
| T27 | costos_indirectos | Rechaza | No se guarda | Rechaza | No se guarda |
| T28 | intereses | Rechaza | No se guarda | Rechaza | No se guarda |
| T29 | arrendamientos | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T30 | depreciacion | Acepta | Ajuste no monetario | Rechaza | No se guarda |
| T31 | amortizacion | Acepta | Ajuste no monetario | Rechaza | No se guarda |
| T32 | depreciacion_amortizacion | Acepta | Ajuste no monetario | Rechaza | No se guarda |
| T33 | sueldos | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T34 | sueldos_ventas | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T35 | honorarios | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T36 | servicios | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T37 | seguros | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T38 | mantenimiento | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T39 | fletes | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T40 | publicidad | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T41 | otros_gastos | Acepta | Integra la utilidad neta | Acepta | Integra la utilidad neta |
| T42 | isr_gasto | Rechaza | No se guarda | Rechaza | No se guarda |
| T43 | ingreso_financiero | Rechaza | No se guarda | Rechaza | No se guarda |
| T44 | perdidas | Rechaza | No se guarda | Rechaza | No se guarda |

## 7. Catorce errores y limites

Cada JSON es la entrada completa de una prueba negativa. Los casos avanzados de flujo, etiquetas, alcance y naturaleza usan cuatro segmentos para aislar el error del campo. Todos deben rechazarse antes de escribir una cuenta.

| Caso | Campo que falla | Datos enviados | Resultado | Que observar |
| --- | --- | --- | --- | --- |
| E01 | code | {"code":"","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | El codigo es obligatorio. |
| E02 | code | {"code":"7.1.01","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| E03 | code | {"code":"1.A.01","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| E04 | code | {"code":"1.1.100","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | Codigo invalido. Use raiz 1 a 6 y hasta cuatro segmentos numericos separados por punto, por ejemplo 1.1.05.04. |
| E05 | code | {"code":"1.1.03","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | El codigo 1.1.03 ya existe (Cuentas por cobrar a clientes). Seleccione esa cuenta en el buscador en lugar de crear otra. |
| E06 | code | {"code":"1.1.99.01","name":"[PRUEBA] Cuenta de ejemplo"} | Rechaza | El grupo padre 1.1.99 no existe. Use el codigo de un grupo existente para ubicar la cuenta. |
| E07 | name | {"code":"6.1.01.98","name":"","convert_parent_to_general":true} | Rechaza | El nombre es obligatorio. |
| E08 | cashflow_bucket, report_bucket | {"code":"1.1.05.04","name":"[PRUEBA] Cuenta de ejemplo","report_bucket":"gasto_operativo"} | Rechaza | Hay varios tratamientos de flujo posibles. Elija el que corresponde a la nueva cuenta.; El rubro gasto_operativo no es compatible con la raiz 1. |
| E09 | nature | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","nature":"mixta","convert_parent_to_general":true} | Rechaza | Naturaleza invalida. |
| E10 | allows_children, balance_scope | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","allows_children":true,"balance_scope":"otro","convert_parent_to_general":true} | Rechaza | Una cuenta de cuatro segmentos no admite un quinto nivel. Use un padre de tres segmentos.; El alcance del saldo debe ser propio, incluye_subcuentas o indeterminado. |
| E11 | cashflow_bucket | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","cashflow_bucket":"desconocido","convert_parent_to_general":true} | Rechaza | Tratamiento de flujo invalido: desconocido. |
| E12 | tags | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","tags":["desconocida"],"convert_parent_to_general":true} | Rechaza | Etiquetas financieras invalidas: desconocida. |
| E13 | is_contra | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","is_contra":false,"nature":"acreedora","convert_parent_to_general":true} | Rechaza | La naturaleza y la opcion de contracuenta no son coherentes. |
| E14 | is_group | {"code":"6.1.01.98","name":"[PRUEBA] Cuenta de ejemplo","is_group":true,"convert_parent_to_general":true} | Rechaza | Los agrupadores se crean expresamente desde Crear grupo, con dos o tres segmentos. |

## 8. Propuesta para cada una de las 192 cuentas

Se consulta el siguiente codigo de cada padre del catalogo inicial. Una consulta valida de dos o tres segmentos sirve para Crear grupo; no habilita una cuenta nueva con saldo. Cuando el padre ya tiene cuatro segmentos se consulta deliberadamente un quinto para comprobar el rechazo. No se ofrece convertir una hoja final en padre.

Por elegir y Por completar indican campos sin propuesta. Las acciones de grupo no reciben saldo ni heredan una partida financiera al guardarse. Los casos de cuenta especifica intermedia requieren conversion expresa y pueden necesitar revisar el alcance del saldo del padre.

| Caso | Padre | Cuenta padre | Codigo consultado | Rubro inicial | Flujo inicial | Naturaleza | Contracuenta | Etiquetas iniciales | Accion necesaria | Consulta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A001 | 1 | ACTIVOS | 1.4 | Por elegir | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A002 | 1.1 | Activos Corriente | 1.1.14 | Activos circulantes | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A003 | 1.1.01 | Caja y equivalentes de efectivo | 1.1.01.04 | Activos circulantes | Conciliación de efectivo | deudora | No | caja | Revisar propuesta | Valida |
| A004 | 1.1.01.01 | Caja general | 1.1.01.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A005 | 1.1.01.02 | Caja chica | 1.1.01.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A006 | 1.1.01.03 | Caja y bancos | 1.1.01.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A007 | 1.1.02 | Bancos | 1.1.02.05 | Activos circulantes | Conciliación de efectivo | deudora | No | caja | Revisar propuesta | Valida |
| A008 | 1.1.02.01 | Banco - cuenta corriente operativa | 1.1.02.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A009 | 1.1.02.02 | Banco - cuenta para proyectos | 1.1.02.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A010 | 1.1.02.03 | Cuenta bancaria de nómina | 1.1.02.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A011 | 1.1.02.04 | Cuenta bancaria de inversiones | 1.1.02.04.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A012 | 1.1.03 | Cuentas por cobrar a clientes | 1.1.03.01 | Activos circulantes | Operación | deudora | No | cxc | Convertir padre y revisar alcance | Valida |
| A013 | 1.1.04 | Cuentas por cobrar | 1.1.04.04 | Activos circulantes | Operación | deudora | No | Sin etiquetas | Revisar propuesta | Valida |
| A014 | 1.1.04.01 | CxC por desarrollo de software | 1.1.04.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A015 | 1.1.04.02 | CxC por servicios de soporte y mantenimiento | 1.1.04.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A016 | 1.1.04.03 | Retenciones y saldos a favor por cobrar | 1.1.04.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A017 | 1.1.05 | Inventarios y suministros tecnológicos | 1.1.05.04 | Activos circulantes | Operación | deudora | No | inventario | Revisar propuesta | Valida |
| A018 | 1.1.05.01 | Inventario de equipos informáticos | 1.1.05.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A019 | 1.1.05.02 | Inventario de repuestos y periféricos | 1.1.05.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A020 | 1.1.05.03 | Inventario de licencias y medios de software | 1.1.05.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A021 | 1.1.06 | Anticipos a proveedores | 1.1.06.01 | Activos circulantes | Operación | deudora | No | anticipos | Convertir padre y revisar alcance | Valida |
| A022 | 1.1.07 | Gastos pagados por anticipado | 1.1.07.01 | Activos circulantes | Operación | deudora | No | anticipos | Convertir padre y revisar alcance | Valida |
| A023 | 1.1.08 | Seguros pagados por anticipado | 1.1.08.01 | Activos circulantes | Operación | deudora | No | anticipos | Convertir padre y revisar alcance | Valida |
| A024 | 1.1.09 | Servicios en la nube pagados por anticipado | 1.1.09.01 | Activos circulantes | Operación | deudora | No | anticipos | Convertir padre y revisar alcance | Valida |
| A025 | 1.1.10 | Estimación para cuentas incobrables | 1.1.10.01 | Activos circulantes | Operación | acreedora | Si | contra_cxc | Convertir padre y revisar alcance; confirmar revision | Valida |
| A026 | 1.1.11 | Inventarios industriales | 1.1.11.04 | Activos circulantes | Operación | deudora | No | inventario | Revisar propuesta | Valida |
| A027 | 1.1.11.01 | Inventario de materia prima | 1.1.11.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A028 | 1.1.11.02 | Inventario de productos en proceso | 1.1.11.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A029 | 1.1.11.03 | Inventario de productos terminados | 1.1.11.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A030 | 1.1.12 | Valores negociables | 1.1.12.04 | Activos circulantes | Inversión | deudora | No | valores_negociables | Convertir padre y revisar alcance | Valida |
| A031 | 1.2 | Activos no corriente | 1.2.15 | Por elegir | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A032 | 1.2.01 | Terrenos | 1.2.01.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A033 | 1.2.02 | Edificios y mejoras | 1.2.02.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A034 | 1.2.03 | Mobiliario y equipo de oficina | 1.2.03.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A035 | 1.2.04 | Equipos tecnológicos | 1.2.04.03 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Revisar propuesta | Valida |
| A036 | 1.2.04.01 | Computadoras y estaciones de trabajo | 1.2.04.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A037 | 1.2.04.02 | Servidores y equipos de red | 1.2.04.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A038 | 1.2.05 | Vehículos | 1.2.05.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A039 | 1.2.06 | Equipos de comunicación | 1.2.06.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A040 | 1.2.07 | Propiedad y equipo en arrendamiento financiero | 1.2.07.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A041 | 1.2.08 | Activos por derecho de uso | 1.2.08.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A042 | 1.2.09 | Proyectos de software en desarrollo | 1.2.09.01 | Otros activos | Inversión | deudora | No | intangibles_brutos | Convertir padre y revisar alcance | Valida |
| A043 | 1.2.10 | Licencias de software de largo plazo | 1.2.10.01 | Otros activos | Inversión | deudora | No | intangibles_brutos | Convertir padre y revisar alcance | Valida |
| A044 | 1.2.11 | Depreciación y amortización acumulada | 1.2.11.07 | Por elegir | Por completar | acreedora | Si | Sin etiquetas | Revisar propuesta; confirmar revision; elegir rubro | Valida |
| A045 | 1.2.11.01 | Depreciación acumulada de mobiliario y oficina | 1.2.11.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A046 | 1.2.11.02 | Depreciación acumulada de equipos tecnológicos | 1.2.11.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A047 | 1.2.11.03 | Depreciación acumulada de servidores y redes | 1.2.11.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A048 | 1.2.11.04 | Amortización acumulada de licencias y software | 1.2.11.04.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A049 | 1.2.11.05 | Depreciación acumulada | 1.2.11.05.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A050 | 1.2.12 | Inversiones a largo plazo | 1.2.12.01 | Otros activos | Inversión | deudora | No | inversion_largo | Convertir padre y revisar alcance | Valida |
| A051 | 1.2.13 | Maquinaria y equipo | 1.2.13.01 | Activos fijos | Inversión | deudora | No | activo_fijo_bruto | Convertir padre y revisar alcance | Valida |
| A052 | 1.3 | Activo diferido | 1.3.04 | Otros activos | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A053 | 1.3.01 | Gastos preoperativos | 1.3.01.01 | Otros activos | Operación | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A054 | 1.3.02 | Seguros de largo plazo pagados por anticipado | 1.3.02.01 | Otros activos | Operación | deudora | No | anticipos | Convertir padre y revisar alcance | Valida |
| A055 | 1.3.03 | Costos de implementación y puesta en marcha | 1.3.03.01 | Otros activos | Inversión | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A056 | 2 | PASIVOS | 2.3 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A057 | 2.1 | Pasivos corrientes | 2.1.14 | Pasivos circulantes | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A058 | 2.1.01 | Proveedores de tecnología y servicios | 2.1.01.01 | Pasivos circulantes | Operación | acreedora | No | proveedores | Convertir padre y revisar alcance | Valida |
| A059 | 2.1.02 | Cuentas por pagar | 2.1.02.04 | Pasivos circulantes | Por completar | acreedora | No | Sin etiquetas | Revisar propuesta; elegir flujo | Valida |
| A060 | 2.1.02.01 | CxP a contratistas y desarrolladores | 2.1.02.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A061 | 2.1.02.02 | Cuentas por pagar a proveedores | 2.1.02.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A062 | 2.1.02.03 | Dividendos por pagar | 2.1.02.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A063 | 2.1.03 | Retenciones y tributos por pagar | 2.1.03.03 | Pasivos circulantes | Operación | acreedora | No | acumulados | Revisar propuesta | Valida |
| A064 | 2.1.03.01 | Impuesto sobre la renta por pagar | 2.1.03.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A065 | 2.1.03.02 | Impuesto sobre la renta retenido por pagar | 2.1.03.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A066 | 2.1.04 | Cuotas obrero-patronales por pagar a la CSS | 2.1.04.05 | Pasivos circulantes | Operación | acreedora | No | acumulados | Revisar propuesta | Valida |
| A067 | 2.1.04.01 | Seguro social por pagar | 2.1.04.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A068 | 2.1.04.02 | Seguro educativo por pagar | 2.1.04.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A069 | 2.1.04.03 | Riesgos profesionales por pagar | 2.1.04.03.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A070 | 2.1.05 | Sueldos y salarios por pagar | 2.1.05.03 | Pasivos circulantes | Operación | acreedora | No | acumulados | Revisar propuesta | Valida |
| A071 | 2.1.05.01 | Vacaciones por pagar | 2.1.05.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A072 | 2.1.05.02 | Décimo tercer mes por pagar | 2.1.05.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A073 | 2.1.06 | Tesoro Nacional - ITBMS por pagar | 2.1.06.02 | Pasivos circulantes | Operación | acreedora | No | acumulados | Revisar propuesta | Valida |
| A074 | 2.1.06.01 | Tesoro Nacional - ITBMS 7% | 2.1.06.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A075 | 2.1.07 | Anticipos recibidos de clientes | 2.1.07.01 | Pasivos circulantes | Operación | acreedora | No | acumulados | Convertir padre y revisar alcance | Valida |
| A076 | 2.1.08 | Documentos por pagar | 2.1.08.02 | Pasivos circulantes | Financiamiento | acreedora | No | deuda | Revisar propuesta | Valida |
| A077 | 2.1.08.01 | Documentos por pagar (préstamo bancario a corto plazo) | 2.1.08.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A078 | 2.1.09 | Gastos acumulados por pagar | 2.1.09.01 | Pasivos circulantes | Operación | acreedora | No | acumulados | Convertir padre y revisar alcance | Valida |
| A079 | 2.1.10 | Porción corriente de la deuda a largo plazo | 2.1.10.01 | Pasivos circulantes | Financiamiento | acreedora | No | deuda | Convertir padre y revisar alcance | Valida |
| A080 | 2.2 | Pasivos no corrientes | 2.2.05 | Pasivos a largo plazo | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A081 | 2.2.01 | Préstamos bancarios a largo plazo | 2.2.01.01 | Pasivos a largo plazo | Financiamiento | acreedora | No | deuda | Convertir padre y revisar alcance | Valida |
| A082 | 2.2.02 | Obligaciones por arrendamientos financieros | 2.2.02.01 | Pasivos a largo plazo | Financiamiento | acreedora | No | deuda | Convertir padre y revisar alcance | Valida |
| A083 | 2.2.03 | Provisiones laborales y legales | 2.2.03.01 | Pasivos a largo plazo | Operación | acreedora | No | acumulados | Convertir padre y revisar alcance | Valida |
| A084 | 2.2.04 | Bonos por pagar | 2.2.04.01 | Pasivos a largo plazo | Financiamiento | acreedora | No | deuda | Convertir padre y revisar alcance | Valida |
| A085 | 3 | Capital (Patrimonio) | 3.5 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A086 | 3.1 | Capital social | 3.1.06 | Capital contable | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A087 | 3.1.01 | Capital común | 3.1.01.01 | Capital contable | Financiamiento | acreedora | No | capital_comun | Convertir padre y revisar alcance | Valida |
| A088 | 3.1.05 | Resultado del ejercicio | 3.1.05.03 | Capital contable | Cierre sin flujo directo | acreedora | No | resultado_ejercicio | Revisar propuesta | Valida |
| A089 | 3.1.05.01 | Utilidad del ejercicio | 3.1.05.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A090 | 3.1.05.02 | Pérdida del ejercicio | 3.1.05.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A091 | 3.2 | Aportes adicionales de socios | 3.2.02 | Capital contable | Financiamiento | acreedora | No | capital_adicional | Crear grupo sin saldo | Valida |
| A092 | 3.2.01 | Capital pagado en exceso del valor nominal | 3.2.01.01 | Capital contable | Financiamiento | acreedora | No | capital_adicional | Convertir padre y revisar alcance | Valida |
| A093 | 3.3 | Reservas legales | 3.3.01 | Capital contable | Sin flujo propio | acreedora | No | reserva_legal | Crear grupo sin saldo | Valida |
| A094 | 3.4 | Resultados acumulados | 3.4.03 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A095 | 3.4.01 | Utilidades o pérdidas acumuladas | 3.4.01.03 | Capital contable | Cierre sin flujo directo | acreedora | No | retenidas | Revisar propuesta | Valida |
| A096 | 3.4.01.01 | Utilidades acumuladas | 3.4.01.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A097 | 3.4.01.02 | Pérdidas acumuladas | 3.4.01.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A098 | 3.4.02 | Dividendos decretados | 3.4.02.01 | Movimientos de cierre del patrimonio | Sin flujo propio | deudora | Si | dividendos_declarados | Convertir padre y revisar alcance; confirmar revision | Valida |
| A099 | 4 | Ingresos | 4.5 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A100 | 4.1 | Ingresos por desarrollo y gestión de software | 4.1.08 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Crear grupo sin saldo | Valida |
| A101 | 4.1.01 | Ingresos por desarrollo de software a la medida | 4.1.01.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A102 | 4.1.02 | Ingresos por implementación de sistemas | 4.1.02.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A103 | 4.1.03 | Ingresos por proyectos de integración de software | 4.1.03.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A104 | 4.1.04 | Ingresos por desarrollo de aplicaciones móviles | 4.1.04.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A105 | 4.1.05 | Ingresos por desarrollo de aplicaciones web | 4.1.05.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A106 | 4.1.06 | Ingresos por migración y transformación de sistemas | 4.1.06.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A107 | 4.1.07 | Ingresos por proyectos de analítica de datos | 4.1.07.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A108 | 4.2 | Ingresos por servicios recurrentes de TI | 4.2.05 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Crear grupo sin saldo | Valida |
| A109 | 4.2.01 | Ingresos por soporte y mantenimiento de software | 4.2.01.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A110 | 4.2.02 | Ingresos por administración de infraestructura tecnológica | 4.2.02.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A111 | 4.2.03 | Ingresos por servicios de ciberseguridad | 4.2.03.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A112 | 4.2.04 | Ingresos por servicios de computación en la nube | 4.2.04.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A113 | 4.3 | Otros ingresos | 4.3.05 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A114 | 4.3.01 | Ingresos por licenciamiento y suscripciones | 4.3.01.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A115 | 4.3.02 | Ingresos por capacitación tecnológica | 4.3.02.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A116 | 4.3.03 | Recuperación de costos | 4.3.03.01 | Ingresos no operativos | Integra la utilidad neta | acreedora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A117 | 4.3.04 | Ingresos financieros | 4.3.04.01 | Ingresos no operativos | Integra la utilidad neta | acreedora | No | ingreso_financiero | Convertir padre y revisar alcance | Valida |
| A118 | 4.4 | Ventas de productos | 4.4.03 | Por elegir | Por completar | acreedora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A119 | 4.4.01 | Ventas brutas | 4.4.01.01 | Ingresos operativos | Integra la utilidad neta | acreedora | No | ventas_brutas | Convertir padre y revisar alcance | Valida |
| A120 | 4.4.02 | Devoluciones y descuentos sobre ventas | 4.4.02.01 | Devoluciones y descuentos | Integra la utilidad neta | deudora | Si | devoluciones | Convertir padre y revisar alcance; confirmar revision | Valida |
| A121 | 5 | Costos | 5.5 | Costo de ventas | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A122 | 5.1 | Costos directos de desarrollo de software | 5.1.08 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Crear grupo sin saldo | Valida |
| A123 | 5.1.01 | Remuneraciones de desarrolladores | 5.1.01.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A124 | 5.1.02 | Remuneraciones de analistas de sistemas | 5.1.02.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A125 | 5.1.03 | Remuneraciones de diseñadores UX/UI | 5.1.03.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A126 | 5.1.04 | Servicios de programación contratados | 5.1.04.01 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A127 | 5.1.05 | Licencias de desarrollo utilizadas en proyectos | 5.1.05.01 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A128 | 5.1.06 | Servicios de nube imputables a proyectos | 5.1.06.01 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A129 | 5.1.07 | Herramientas tecnológicas imputables a proyectos | 5.1.07.01 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A130 | 5.2 | Costos directos de implementación | 5.2.04 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Crear grupo sin saldo | Valida |
| A131 | 5.2.01 | Mano de obra directa de implementación | 5.2.01.03 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Revisar propuesta | Valida |
| A132 | 5.2.01.01 | Ingenieros de implementación | 5.2.01.01.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A133 | 5.2.01.02 | Técnicos de soporte de proyectos | 5.2.01.02.01 | Por elegir | Por completar | No aplica | No | Sin etiquetas | No admite quinto nivel | Rechaza |
| A134 | 5.2.02 | Horas extras del personal de proyectos | 5.2.02.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A135 | 5.2.03 | Cargas sociales de mano de obra directa | 5.2.03.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A136 | 5.3 | Costos indirectos de tecnología | 5.3.11 | Costo de ventas | Por completar | deudora | No | costos_indirectos | Crear grupo sin saldo; elegir flujo | Valida |
| A137 | 5.3.01 | Infraestructura cloud y hosting | 5.3.01.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A138 | 5.3.02 | Licencias y herramientas de software | 5.3.02.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A139 | 5.3.03 | Mantenimiento de equipos y servidores | 5.3.03.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A140 | 5.3.04 | Depreciación de equipos tecnológicos de producción | 5.3.04.01 | Costo de ventas | Ajuste no monetario | deudora | No | costos_indirectos, depreciacion | Convertir padre y revisar alcance | Valida |
| A141 | 5.3.05 | Energía eléctrica del centro de operaciones | 5.3.05.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A142 | 5.3.06 | Conectividad e internet de operación | 5.3.06.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A143 | 5.3.07 | Seguridad física y lógica de infraestructura | 5.3.07.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A144 | 5.3.08 | Seguros de infraestructura tecnológica | 5.3.08.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A145 | 5.3.09 | Consumibles y periféricos de operación | 5.3.09.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A146 | 5.3.10 | Servicios de respaldo y continuidad operativa | 5.3.10.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A147 | 5.4 | Costos industriales | 5.4.04 | Costo de ventas | Integra la utilidad neta | deudora | No | Sin etiquetas | Crear grupo sin saldo | Valida |
| A148 | 5.4.01 | Costo de materiales | 5.4.01.01 | Costo de ventas | Integra la utilidad neta | deudora | No | materiales | Convertir padre y revisar alcance | Valida |
| A149 | 5.4.02 | Costos indirectos de fabricación | 5.4.02.01 | Costo de ventas | Integra la utilidad neta | deudora | No | costos_indirectos | Convertir padre y revisar alcance | Valida |
| A150 | 5.4.03 | Mano de obra directa | 5.4.03.01 | Costo de ventas | Integra la utilidad neta | deudora | No | mano_obra | Convertir padre y revisar alcance | Valida |
| A151 | 6 | Gastos | 6.8 | Por elegir | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A152 | 6.1 | Gastos administrativos | 6.1.15 | Gastos de operación | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir flujo | Valida |
| A153 | 6.1.01 | Sueldos administrativos | 6.1.01.01 | Gastos de operación | Integra la utilidad neta | deudora | No | sueldos | Convertir padre y revisar alcance | Valida |
| A154 | 6.1.02 | Honorarios profesionales administrativos | 6.1.02.01 | Gastos de operación | Integra la utilidad neta | deudora | No | honorarios | Convertir padre y revisar alcance | Valida |
| A155 | 6.1.03 | Alquiler de oficinas | 6.1.03.01 | Gastos de operación | Integra la utilidad neta | deudora | No | arrendamientos | Convertir padre y revisar alcance | Valida |
| A156 | 6.1.04 | Servicios públicos y telecomunicaciones administrativas | 6.1.04.01 | Gastos de operación | Integra la utilidad neta | deudora | No | servicios | Convertir padre y revisar alcance | Valida |
| A157 | 6.1.05 | Papelería y útiles de oficina | 6.1.05.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A158 | 6.1.06 | Software administrativo y contable | 6.1.06.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A159 | 6.1.07 | Depreciación y amortización de activos administrativos | 6.1.07.01 | Gastos de operación | Ajuste no monetario | deudora | No | depreciacion_amortizacion | Convertir padre y revisar alcance | Valida |
| A160 | 6.1.08 | Mantenimiento de oficinas | 6.1.08.01 | Gastos de operación | Integra la utilidad neta | deudora | No | mantenimiento | Convertir padre y revisar alcance | Valida |
| A161 | 6.1.09 | Gasto por amortización de intangibles | 6.1.09.01 | Gastos de operación | Ajuste no monetario | deudora | No | amortizacion | Convertir padre y revisar alcance | Valida |
| A162 | 6.1.10 | Gasto por depreciación | 6.1.10.01 | Gastos de operación | Ajuste no monetario | deudora | No | depreciacion | Convertir padre y revisar alcance | Valida |
| A163 | 6.1.11 | Mantenimiento | 6.1.11.01 | Gastos de operación | Integra la utilidad neta | deudora | No | mantenimiento | Convertir padre y revisar alcance | Valida |
| A164 | 6.1.12 | Otros gastos generales | 6.1.12.01 | Gastos de operación | Integra la utilidad neta | deudora | No | otros_gastos | Convertir padre y revisar alcance | Valida |
| A165 | 6.1.13 | Seguros | 6.1.13.01 | Gastos de operación | Integra la utilidad neta | deudora | No | seguros | Convertir padre y revisar alcance | Valida |
| A166 | 6.2 | Gastos de ventas y comercialización | 6.2.08 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Crear grupo sin saldo | Valida |
| A167 | 6.2.01 | Publicidad y mercadeo digital | 6.2.01.01 | Gastos de operación | Integra la utilidad neta | deudora | No | publicidad | Convertir padre y revisar alcance | Valida |
| A168 | 6.2.02 | Gastos de propuestas y licitaciones tecnológicas | 6.2.02.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A169 | 6.2.03 | Demostraciones y pruebas de concepto | 6.2.03.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A170 | 6.2.04 | Viáticos comerciales | 6.2.04.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A171 | 6.2.05 | Fletes y distribución | 6.2.05.01 | Gastos de operación | Integra la utilidad neta | deudora | No | fletes | Convertir padre y revisar alcance | Valida |
| A172 | 6.2.06 | Sueldos y comisiones de ventas | 6.2.06.01 | Gastos de operación | Integra la utilidad neta | deudora | No | sueldos_ventas | Convertir padre y revisar alcance | Valida |
| A173 | 6.3 | Gastos financieros | 6.3.04 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | Sin etiquetas | Crear grupo sin saldo | Valida |
| A174 | 6.3.01 | Intereses por préstamos bancarios | 6.3.01.01 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | intereses | Convertir padre y revisar alcance | Valida |
| A175 | 6.3.02 | Comisiones y gastos bancarios | 6.3.02.01 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A176 | 6.3.03 | Intereses por arrendamientos financieros | 6.3.03.01 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | intereses | Convertir padre y revisar alcance | Valida |
| A177 | 6.4 | Gastos fiscales y legales | 6.4.05 | Por elegir | Por completar | deudora | No | Sin etiquetas | Crear grupo sin saldo; elegir rubro | Valida |
| A178 | 6.4.01 | Multas y recargos fiscales | 6.4.01.01 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A179 | 6.4.02 | Asesoría legal, fiscal y corporativa | 6.4.02.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A180 | 6.4.03 | Tasas y derechos legales | 6.4.03.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A181 | 6.4.04 | Impuesto sobre la renta del periodo | 6.4.04.01 | Impuesto sobre la renta | Integra la utilidad neta | deudora | No | isr_gasto | Convertir padre y revisar alcance | Valida |
| A182 | 6.5 | Servicios básicos | 6.5.04 | Gastos de operación | Integra la utilidad neta | deudora | No | servicios | Crear grupo sin saldo | Valida |
| A183 | 6.5.01 | Agua | 6.5.01.01 | Gastos de operación | Integra la utilidad neta | deudora | No | servicios | Convertir padre y revisar alcance | Valida |
| A184 | 6.5.02 | Energía eléctrica | 6.5.02.01 | Gastos de operación | Integra la utilidad neta | deudora | No | servicios | Convertir padre y revisar alcance | Valida |
| A185 | 6.5.03 | Telefonía e internet | 6.5.03.01 | Gastos de operación | Integra la utilidad neta | deudora | No | servicios | Convertir padre y revisar alcance | Valida |
| A186 | 6.6 | Gastos asociados al ITBMS | 6.6.05 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Crear grupo sin saldo | Valida |
| A187 | 6.6.01 | ITBMS no acreditable por adquisición de bienes | 6.6.01.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A188 | 6.6.02 | ITBMS no acreditable por prestación de servicios | 6.6.02.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A189 | 6.6.03 | ITBMS no acreditable en importaciones | 6.6.03.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A190 | 6.6.04 | Ajustes y regularizaciones de ITBMS | 6.6.04.01 | Gastos de operación | Integra la utilidad neta | deudora | No | Sin etiquetas | Convertir padre y revisar alcance | Valida |
| A191 | 6.7 | Otras pérdidas no operativas | 6.7.02 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | perdidas | Crear grupo sin saldo | Valida |
| A192 | 6.7.01 | Otras pérdidas no operativas | 6.7.01.01 | Gastos y pérdidas no operativos | Integra la utilidad neta | deudora | No | perdidas | Convertir padre y revisar alcance | Valida |

## 9. Veintiun casos numericos

Se usan dos periodos independientes, 2024 y 2025, de tipo Estados financieros cerrados. Cada caso empieza de cero y utiliza solo los saldos indicados. El ISR configurado es 25 %. Los importes son de presentacion: se convierten a Debe/Haber segun el rubro, sin invertirlos dos veces.

Los **19 casos con fichas permitidas concilian**. F18 y F19 prueban ajustes de ficha que ahora se rechazan: sus cifras muestran unicamente lo que pasaria al forzarlos directamente en el motor, eludiendo el servidor. No representan una operacion permitida en el formulario. F20 usa Financiamiento 200 y diferencia cero; no duplica padre e hija.

### 9.1. Resultados esperados

| Caso | Que ocurre | Utilidad neta | Operacion | Inversion | Financiamiento | Diferencia de conciliacion | Control de ficha |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F01 | Comprar inventario en efectivo | 0.00 | -200.00 | 0 | 0 | 0.00 | Acepta |
| F02 | Comprar inventario a crédito | 0.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F03 | Pagar deuda con proveedor | 0.00 | -200.00 | 0 | 0 | 0.00 | Acepta |
| F04 | Cobrar cuenta pendiente | 0.00 | 200.00 | 0 | 0 | 0.00 | Acepta |
| F05 | Comprar maquinaria en efectivo | 0.00 | 0.00 | -300 | 0 | 0.00 | Acepta |
| F06 | Recibir préstamo bancario | 0.00 | 0.00 | 0 | 500 | 0.00 | Acepta |
| F07 | Pagar principal de préstamo | 0.00 | 0.00 | 0 | -200 | 0.00 | Acepta |
| F08 | Recibir aporte de capital | 0.00 | 0.00 | 0 | 400 | 0.00 | Acepta |
| F09 | Venta de servicio cobrada; ISR por pagar | 225.00 | 300.00 | 0 | 0 | 0.00 | Acepta |
| F10 | Venta de servicio a crédito; ISR por pagar | 225.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F11 | Pagar gasto administrativo | -100.00 | -100.00 | 0 | 0 | 0.00 | Acepta |
| F12 | Registrar depreciación sin pago | -100.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F13 | Registrar amortización sin pago | -100.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F14 | Decretar dividendos sin pagarlos | 0.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F15 | Pagar dividendos pendientes | 0.00 | 0.00 | 0 | -100 | 0.00 | Acepta |
| F16 | Transferencia entre cuentas de efectivo | 0.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F17 | Reconocimiento de derecho de uso sin efectivo | 0.00 | 0.00 | 0 | 0 | 0.00 | Acepta |
| F18 | Gasto con flujo Financiamiento forzado | -100.00 | -100.00 | 0 | 100 | 100.00 | Rechaza |
| F19 | Banco sin etiqueta caja | 0.00 | 0.00 | 0 | 0 | 300.00 | Rechaza |
| F20 | General incluye subcuentas: exclusion del doble conteo | 0.00 | 0.00 | 0 | 200 | 0.00 | Acepta |
| F21 | General propio: cambios adicionales | 0.00 | 0.00 | 0 | 400 | 0.00 | Acepta |

### 9.2. Datos de cada caso

#### F01. Comprar inventario en efectivo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 800 |
| 1.1.05.01 | Inventario de equipos informáticos | 0 | 200 |
| 3.1.01 | Capital común | 1000 | 1000 |

#### F02. Comprar inventario a crédito

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 1.1.05.01 | Inventario de equipos informáticos | 0 | 200 |
| 2.1.02.02 | Cuentas por pagar a proveedores | 0 | 200 |
| 3.1.01 | Capital común | 1000 | 1000 |

#### F03. Pagar deuda con proveedor

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 800 |
| 2.1.02.02 | Cuentas por pagar a proveedores | 200 | 0 |
| 3.1.01 | Capital común | 800 | 800 |

#### F04. Cobrar cuenta pendiente

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1200 |
| 1.1.03 | Cuentas por cobrar a clientes | 200 | 0 |
| 3.1.01 | Capital común | 1200 | 1200 |

#### F05. Comprar maquinaria en efectivo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 700 |
| 1.2.13 | Maquinaria y equipo | 0 | 300 |
| 3.1.01 | Capital común | 1000 | 1000 |

#### F06. Recibir préstamo bancario

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1500 |
| 2.2.01 | Préstamos bancarios a largo plazo | 0 | 500 |
| 3.1.01 | Capital común | 1000 | 1000 |

#### F07. Pagar principal de préstamo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 800 |
| 2.2.01 | Préstamos bancarios a largo plazo | 500 | 300 |
| 3.1.01 | Capital común | 500 | 500 |

#### F08. Recibir aporte de capital

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1400 |
| 3.1.01 | Capital común | 1000 | 1400 |

#### F09. Venta de servicio cobrada; ISR por pagar

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1300 |
| 2.1.03.01 | Impuesto sobre la renta por pagar | 0 | 75 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.01 | Utilidades acumuladas | 0 | 225 |
| 4.4.01 | Ventas brutas | 0 | 300 |

#### F10. Venta de servicio a crédito; ISR por pagar

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 1.1.03 | Cuentas por cobrar a clientes | 0 | 300 |
| 2.1.03.01 | Impuesto sobre la renta por pagar | 0 | 75 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.01 | Utilidades acumuladas | 0 | 225 |
| 4.4.01 | Ventas brutas | 0 | 300 |

#### F11. Pagar gasto administrativo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 900 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.02 | Pérdidas acumuladas | 0 | -100 |
| 6.1.03 | Alquiler de oficinas | 0 | 100 |

#### F12. Registrar depreciación sin pago

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 1.2.11.05 | Depreciación acumulada | 0 | -100 |
| 1.2.13 | Maquinaria y equipo | 500 | 500 |
| 3.1.01 | Capital común | 1500 | 1500 |
| 3.4.01.02 | Pérdidas acumuladas | 0 | -100 |
| 6.1.10 | Gasto por depreciación | 0 | 100 |

#### F13. Registrar amortización sin pago

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 1.2.10 | Licencias de software de largo plazo | 200 | 200 |
| 1.2.11.04 | Amortización acumulada de licencias y software | 0 | -100 |
| 3.1.01 | Capital común | 1200 | 1200 |
| 3.4.01.02 | Pérdidas acumuladas | 0 | -100 |
| 6.1.09 | Gasto por amortización de intangibles | 0 | 100 |

#### F14. Decretar dividendos sin pagarlos

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 2.1.02.03 | Dividendos por pagar | 0 | 100 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.02 | Pérdidas acumuladas | 0 | -100 |
| 3.4.02 | Dividendos decretados | 0 | 100 |

#### F15. Pagar dividendos pendientes

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 900 |
| 2.1.02.03 | Dividendos por pagar | 100 | 0 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.02 | Pérdidas acumuladas | -100 | -100 |

#### F16. Transferencia entre cuentas de efectivo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 700 |
| 1.1.02.01 | Banco - cuenta corriente operativa | 0 | 300 |
| 3.1.01 | Capital común | 1000 | 1000 |

#### F17. Reconocimiento de derecho de uso sin efectivo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1000 |
| 1.2.08 | Activos por derecho de uso | 0 | 300 |
| 2.2.02 | Obligaciones por arrendamientos financieros | 0 | 300 |
| 3.1.01 | Capital común | 1000 | 1000 |
| Cuenta | Actividad | Tipo | Importe firmado | Sin efectivo |
|---|---|---|---|---|
| 1.2.08 | inversion | compra | -300 | Sí |
| 2.2.02 | financiamiento | prestamo | 300 | Sí |

#### F18. Gasto con flujo Financiamiento forzado

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 900 |
| 3.1.01 | Capital común | 1000 | 1000 |
| 3.4.01.02 | Pérdidas acumuladas | 0 | -100 |
| 6.1.03 | Alquiler de oficinas | 0 | 100 |

**Ajustes de ficha necesarios para esta prueba:** {"6.1.03": {"cashflow_bucket": "financiamiento"}}

**Resultado de la ficha: rechaza.** Se calcula tambien el efecto de una entrada cruda forzada en el motor para demostrar el problema que evita el validador.

#### F19. Banco sin etiqueta caja

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 700 |
| 1.1.02.01 | Banco - cuenta corriente operativa | 0 | 300 |
| 3.1.01 | Capital común | 1000 | 1000 |

**Ajustes de ficha necesarios para esta prueba:** {"1.1.02.01": {"tags": []}}

**Resultado de la ficha: rechaza.** Se calcula tambien el efecto de una entrada cruda forzada en el motor para demostrar el problema que evita el validador.

#### F20. General incluye subcuentas: exclusion del doble conteo

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1000 | 1200 |
| 3.2 | Aportes adicionales de socios | 1000 | 1200 |
| 3.2.01 | Capital pagado en exceso del valor nominal | 200 | 400 |

**Ajustes de ficha necesarios para esta prueba:** {"3.2": {"balance_scope": "incluye_subcuentas"}}

El padre incluye el detalle. El cambio de 200 se cuenta una vez: Financiamiento 200 y diferencia cero.

#### F21. General propio: cambios adicionales

| Código | Cuenta | Saldo 2024 | Saldo 2025 |
|---|---|---|---|
| 1.1.01.03 | Caja y bancos | 1200 | 1600 |
| 3.2 | Aportes adicionales de socios | 1000 | 1200 |
| 3.2.01 | Capital pagado en exceso del valor nominal | 200 | 400 |

## 10. Las 172,032 combinaciones

Se cruzan los 192 codigos consultados del anexo A con 14 rubros, 8 flujos, 2 opciones de contracuenta y 4 modalidades de uso: especifica, general propio, general incluye_subcuentas y general indeterminado. Se envian etiquetas vacias y rubro/flujo explicitos. La conversion de padres especificos se indica solo en los parametros de la validacion, sin modificar su ficha.

Los codigos de dos, tres o cinco segmentos se rechazan como altas con saldo; los de cuatro no admiten hijos. Por eso no todas las combinaciones son entradas aceptables. Un rechazo correcto es parte de la cobertura. El informe separa las aceptadas confirmadas de las aceptadas pendientes de revision. Los totales por raiz se recalculan al ejecutar --full; no se reutilizan las cifras de versiones anteriores.

## 11. Que comprueba y que no comprueba

- Se contrastan expectativas vigentes con HTTP, validacion y motor, segun el grupo de casos.
- F18 y F19 deben rechazarse en la ficha; F20 debe conciliar sin duplicacion.
- P31 sigue siendo una limitacion: el nombre no determina automaticamente el significado contable.
- Una consulta de prefijo no garantiza permiso para crear saldo en ese nivel.
- La coherencia tecnica no sustituye comprobar el concepto y los movimientos reales.
- Estas pruebas usan SQLite temporal y motor puro. No certifican PostgreSQL, concurrencia real ni navegador.
