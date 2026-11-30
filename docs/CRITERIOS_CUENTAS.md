# Criterios contables de las cuentas condicionales

Estas cuentas admiten mas de un tratamiento segun el hecho economico que
registren. El criterio explica por que quedaron con el rubro y el flujo que
tienen, de modo que la clasificacion pueda sustentarse al revisarla.

El sistema **no muestra** estos textos: no son notas de la cuenta ni
advertencias en pantalla. Viajan en el catalogo bajo `criterio_documentado`,
una clave que el cargador de seeds ignora, y se publican aqui con
`scripts/build_account_criteria_doc.py`. Ninguna de estas cuentas esta
marcada como pendiente de revision.

Cuentas con criterio conservado: **27**.


## 1 · Activos

### 1.1.10 · Estimación para cuentas incobrables

Clasificacion vigente: rubro `activo_corriente`; flujo `operacion`; naturaleza acreedora; contracuenta; etiquetas `contra_cxc`.

- Usar variación de CxC netas o ajuste separado de incobrables, nunca ambos por el mismo importe.

### 1.1.12 · Valores negociables

Clasificacion vigente: rubro `activo_corriente`; flujo `inversion`; naturaleza deudora; etiquetas `valores_negociables`.

- Inversión por defecto; evaluar equivalentes de efectivo o negociación habitual.

### 1.2.07 · Propiedad y equipo en arrendamiento financiero

Clasificacion vigente: rubro `activo_fijo`; flujo `inversion`; naturaleza deudora; etiquetas `activo_fijo_bruto`.

- Excluir adquisición inicial no monetaria y reclasificaciones.

### 1.2.08 · Activos por derecho de uso

Clasificacion vigente: rubro `activo_fijo`; flujo `inversion`; naturaleza deudora; etiquetas `activo_fijo_bruto`.

- Excluir reconocimiento inicial no monetario; evitar duplicar con 1.2.07.

### 1.2.09 · Proyectos de software en desarrollo

Clasificacion vigente: rubro `otros_activos`; flujo `inversion`; naturaleza deudora; etiquetas `intangibles_brutos`.

- Capitalizar desarrollo solo si cumple criterios de reconocimiento; investigación y otros costos no elegibles se llevan a resultados.

### 1.3.01 · Gastos preoperativos

Clasificacion vigente: rubro `otros_activos`; flujo `operacion`; naturaleza deudora.

- No capitalizar gastos de apertura por defecto; reclasificar a gasto operativo salvo activo que cumpla criterios de reconocimiento. Conservar código histórico hasta revisar saldo.

### 1.3.03 · Costos de implementación y puesta en marcha

Clasificacion vigente: rubro `otros_activos`; flujo `inversion`; naturaleza deudora.

- Separar gasto de puesta en marcha de costos directamente atribuibles a un activo reconocible; solo estos últimos pueden capitalizarse.


## 2 · Pasivos

### 2.1.02.03 · Dividendos por pagar

Clasificacion vigente: rubro `pasivo_corriente`; flujo `financiamiento`; naturaleza acreedora; etiquetas `dividendos_por_pagar`.

- Dividendos pagados = saldo inicial por pagar + dividendos decretados - saldo final por pagar, ajustado por movimientos no monetarios.

### 2.1.03 · Retenciones y tributos por pagar

Clasificacion vigente: rubro `pasivo_corriente`; flujo `operacion`; naturaleza acreedora; etiquetas `acumulados`.

- Nodo mixto: sumar saldo propio y descendientes una sola vez; nunca registrar el subtotal de los hijos como saldo propio. Requiere soporte explícito del motor.

### 2.1.03.02 · Impuesto sobre la renta retenido por pagar

Clasificacion vigente: rubro `pasivo_corriente`; flujo `operacion`; naturaleza acreedora; etiquetas `acumulados`.

- Migrar referencias del código anterior; no crear un duplicado. Excluir de ISR propio del periodo.

### 2.1.10 · Porción corriente de la deuda a largo plazo

Clasificacion vigente: rubro `pasivo_corriente`; flujo `financiamiento`; naturaleza acreedora; etiquetas `deuda`.

- Combinar deuda corriente y no corriente; excluir reclasificación de vencimientos.

### 2.2.02 · Obligaciones por arrendamientos financieros

Clasificacion vigente: rubro `pasivo_largo`; flujo `financiamiento`; naturaleza acreedora; etiquetas `deuda`.

- Principal pagado en financiamiento; excluir reconocimiento inicial y reclasificaciones.

### 2.2.03 · Provisiones laborales y legales

Clasificacion vigente: rubro `pasivo_largo`; flujo `operacion`; naturaleza acreedora; etiquetas `acumulados`.

- Conciliar provisión inicial, gasto, pagos y otros movimientos; no duplicar ajustes.


## 3 · Capital

### 3.1.01 · Capital común

Clasificacion vigente: rubro `patrimonio`; flujo `financiamiento`; naturaleza acreedora; etiquetas `capital_comun`.

- Solo aportaciones monetarias en financiamiento.

### 3.2 · Aportes adicionales de socios

Clasificacion vigente: rubro `patrimonio`; flujo `financiamiento`; naturaleza acreedora; etiquetas `capital_adicional`.

- Solo aportaciones monetarias; saldo propio no incluye hijos.
- Nodo mixto: sumar saldo propio y descendientes una sola vez; nunca registrar el subtotal de los hijos como saldo propio. Requiere soporte explícito del motor.

### 3.2.01 · Capital pagado en exceso del valor nominal

Clasificacion vigente: rubro `patrimonio`; flujo `financiamiento`; naturaleza acreedora; etiquetas `capital_adicional`.

- Solo aportaciones monetarias.

### 3.4.02 · Dividendos decretados

Clasificacion vigente: rubro `cierre_patrimonio`; flujo `sin_flujo`; naturaleza deudora; contracuenta; etiquetas `dividendos_declarados`.

- No es pago por sí solo; usar para calcular dividendos pagados.


## 4 · Ingresos

### 4.3.03 · Recuperación de costos

Clasificacion vigente: rubro `ingreso_no_operativo`; flujo `utilidad_neta`; naturaleza acreedora.

- Si es actividad ordinaria, reclasificar a ingreso operativo; si es recuperación incidental, mantener rubro.

### 4.3.04 · Ingresos financieros

Clasificacion vigente: rubro `ingreso_no_operativo`; flujo `utilidad_neta`; naturaleza acreedora; etiquetas `ingreso_financiero`.

- Intereses cobrados en operación según política académica; si se adopta otra política, ajustar utilidad y reclasificar cobros.


## 6 · Gastos

### 6.3.01 · Intereses por préstamos bancarios

Nombre del caso: Gastos por intereses.

Clasificacion vigente: rubro `gasto_no_operativo`; flujo `utilidad_neta`; naturaleza deudora; etiquetas `intereses`.

- Intereses pagados en operación según política académica; ajustar devengo pendiente sin duplicar.

### 6.3.03 · Intereses por arrendamientos financieros

Clasificacion vigente: rubro `gasto_no_operativo`; flujo `utilidad_neta`; naturaleza deudora; etiquetas `intereses`.

- Si el saldo incluye principal, separar antes de usar. Intereses operativos bajo política académica propuesta.

### 6.4.04 · Impuesto sobre la renta del periodo

Clasificacion vigente: rubro `isr`; flujo `utilidad_neta`; naturaleza deudora; etiquetas `isr_gasto`.

- ISR calculado por motor; no sumar saldo capturado al ISR calculado.

### 6.6.01 · ITBMS no acreditable por adquisición de bienes

Clasificacion vigente: rubro `gasto_operativo`; flujo `utilidad_neta`; naturaleza deudora.

- Impuesto no recuperable: incorporar al costo del inventario o activo si corresponde; gasto solo si corresponde a consumo del periodo.

### 6.6.02 · ITBMS no acreditable por prestación de servicios

Clasificacion vigente: rubro `gasto_operativo`; flujo `utilidad_neta`; naturaleza deudora.

- Incorporar al costo del activo cuando sea atribuible; de otro modo gasto según función.

### 6.6.03 · ITBMS no acreditable en importaciones

Clasificacion vigente: rubro `gasto_operativo`; flujo `utilidad_neta`; naturaleza deudora.

- Incorporar al costo del inventario o activo importado cuando corresponda.

### 6.6.04 · Ajustes y regularizaciones de ITBMS

Clasificacion vigente: rubro `gasto_operativo`; flujo `utilidad_neta`; naturaleza deudora.

- Clasificar según origen del ajuste, no asumir gasto operativo automáticamente.

### 6.7.01 · Otras pérdidas no operativas

Clasificacion vigente: rubro `gasto_no_operativo`; flujo `utilidad_neta`; naturaleza deudora; etiquetas `perdidas`.

- Separar pérdidas no monetarias o por venta de activos de desembolsos reales.
