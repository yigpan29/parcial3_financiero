# Clasificación de las cuentas del catálogo

Generado desde la base de datos en ejecución (192 cuentas: 43 grupos, 2 generales y 147 específicas). Muestra qué es cada cuenta y qué tratamiento recibe en los reportes.

## Cómo leer las columnas

- **Tipo:** *Grupo* solo agrupa y no recibe saldo. *Específica* recibe saldo y no tiene subcuentas. *General* recibe saldo y además tiene subcuentas.
- **Rubro:** línea del estado financiero donde se suma la cuenta.
- **Naturaleza:** lado donde crece la cuenta. Con `*` es contracuenta: va al lado contrario de su rubro y **resta** dentro de él.
- **Flujo:** cómo entra en el flujo de efectivo.
- **Etiquetas:** marcas que usan las razones financieras y los cálculos (por ejemplo `cxc`, `inventario`, `retenidas`).

## Catálogo

| Código | Cuenta | Tipo | Rubro (dónde aparece) | Naturaleza | Flujo | Etiquetas |
|---|---|---|---|---|---|---|
| **1** | **ACTIVOS** | Grupo | | | | |
| **1.1** | &nbsp;&nbsp;**Activos Corriente** | Grupo | | | | |
| **1.1.01** | &nbsp;&nbsp;&nbsp;&nbsp;**Caja y equivalentes de efectivo** | Grupo | | | | |
| 1.1.01.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Caja general | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.01.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Caja chica | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.01.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Caja y bancos | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| **1.1.02** | &nbsp;&nbsp;&nbsp;&nbsp;**Bancos** | Grupo | | | | |
| 1.1.02.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Banco - cuenta corriente operativa | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.02.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Banco - cuenta para proyectos | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.02.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Cuenta bancaria de nómina | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.02.04 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Cuenta bancaria de inversiones | Específica | Balance · Activos circulantes | Deudora | Concilia con la caja | caja |
| 1.1.03 | &nbsp;&nbsp;&nbsp;&nbsp;Cuentas por cobrar a clientes <br><sub>Altamira: Cuentas por cobrar comerciales</sub> | Específica | Balance · Activos circulantes | Deudora | Operación | cxc |
| **1.1.04** | &nbsp;&nbsp;&nbsp;&nbsp;**Cuentas por cobrar** | Grupo | | | | |
| 1.1.04.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;CxC por desarrollo de software | Específica | Balance · Activos circulantes | Deudora | Operación | cxc |
| 1.1.04.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;CxC por servicios de soporte y mantenimiento | Específica | Balance · Activos circulantes | Deudora | Operación | cxc |
| 1.1.04.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Retenciones y saldos a favor por cobrar | Específica | Balance · Activos circulantes | Deudora | Operación |  |
| **1.1.05** | &nbsp;&nbsp;&nbsp;&nbsp;**Inventarios y suministros tecnológicos** | Grupo | | | | |
| 1.1.05.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de equipos informáticos | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.05.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de repuestos y periféricos | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.05.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de licencias y medios de software | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.06 | &nbsp;&nbsp;&nbsp;&nbsp;Anticipos a proveedores | Específica | Balance · Activos circulantes | Deudora | Operación | anticipos |
| 1.1.07 | &nbsp;&nbsp;&nbsp;&nbsp;Gastos pagados por anticipado | Específica | Balance · Activos circulantes | Deudora | Operación | anticipos |
| 1.1.08 | &nbsp;&nbsp;&nbsp;&nbsp;Seguros pagados por anticipado | Específica | Balance · Activos circulantes | Deudora | Operación | anticipos |
| 1.1.09 | &nbsp;&nbsp;&nbsp;&nbsp;Servicios en la nube pagados por anticipado | Específica | Balance · Activos circulantes | Deudora | Operación | anticipos |
| 1.1.10 | &nbsp;&nbsp;&nbsp;&nbsp;Estimación para cuentas incobrables | Específica | Balance · Activos circulantes | Acreedora * | Operación | contra_cxc |
| **1.1.11** | &nbsp;&nbsp;&nbsp;&nbsp;**Inventarios industriales** | Grupo | | | | |
| 1.1.11.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de materia prima | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.11.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de productos en proceso | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.11.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Inventario de productos terminados | Específica | Balance · Activos circulantes | Deudora | Operación | inventario |
| 1.1.12 | &nbsp;&nbsp;&nbsp;&nbsp;Valores negociables | Específica | Balance · Activos circulantes | Deudora | Inversión | valores_negociables |
| **1.2** | &nbsp;&nbsp;**Activos no corriente** | Grupo | | | | |
| 1.2.01 | &nbsp;&nbsp;&nbsp;&nbsp;Terrenos | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.02 | &nbsp;&nbsp;&nbsp;&nbsp;Edificios y mejoras <br><sub>Altamira: Edificios</sub> | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.03 | &nbsp;&nbsp;&nbsp;&nbsp;Mobiliario y equipo de oficina | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| **1.2.04** | &nbsp;&nbsp;&nbsp;&nbsp;**Equipos tecnológicos** | Grupo | | | | |
| 1.2.04.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Computadoras y estaciones de trabajo | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.04.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Servidores y equipos de red | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.05 | &nbsp;&nbsp;&nbsp;&nbsp;Vehículos <br><sub>Altamira: Equipo de transporte</sub> | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.06 | &nbsp;&nbsp;&nbsp;&nbsp;Equipos de comunicación | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.07 | &nbsp;&nbsp;&nbsp;&nbsp;Propiedad y equipo en arrendamiento financiero | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.08 | &nbsp;&nbsp;&nbsp;&nbsp;Activos por derecho de uso | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| 1.2.09 | &nbsp;&nbsp;&nbsp;&nbsp;Proyectos de software en desarrollo | Específica | Balance · Otros activos | Deudora | Inversión | intangibles_brutos |
| 1.2.10 | &nbsp;&nbsp;&nbsp;&nbsp;Licencias de software de largo plazo <br><sub>Altamira: Activos intangibles (software y licencias)</sub> | Específica | Balance · Otros activos | Deudora | Inversión | intangibles_brutos |
| **1.2.11** | &nbsp;&nbsp;&nbsp;&nbsp;**Depreciación y amortización acumulada** | Grupo | | | | |
| 1.2.11.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Depreciación acumulada de mobiliario y oficina | Específica | Balance · Activos fijos (neto de depreciación) | Acreedora * | Sin flujo | depreciacion_acumulada |
| 1.2.11.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Depreciación acumulada de equipos tecnológicos | Específica | Balance · Activos fijos (neto de depreciación) | Acreedora * | Sin flujo | depreciacion_acumulada |
| 1.2.11.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Depreciación acumulada de servidores y redes | Específica | Balance · Activos fijos (neto de depreciación) | Acreedora * | Sin flujo | depreciacion_acumulada |
| 1.2.11.04 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Amortización acumulada de licencias y software <br><sub>Altamira: Amortización acumulada de intangibles</sub> | Específica | Balance · Otros activos | Acreedora * | Sin flujo | amortizacion_acumulada |
| 1.2.11.05 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Depreciación acumulada | Específica | Balance · Activos fijos (neto de depreciación) | Acreedora * | Sin flujo | depreciacion_acumulada |
| 1.2.12 | &nbsp;&nbsp;&nbsp;&nbsp;Inversiones a largo plazo | Específica | Balance · Otros activos | Deudora | Inversión | inversion_largo |
| 1.2.13 | &nbsp;&nbsp;&nbsp;&nbsp;Maquinaria y equipo | Específica | Balance · Activos fijos (neto de depreciación) | Deudora | Inversión | activo_fijo_bruto |
| **1.3** | &nbsp;&nbsp;**Activo diferido** | Grupo | | | | |
| 1.3.01 | &nbsp;&nbsp;&nbsp;&nbsp;Gastos preoperativos | Específica | Balance · Otros activos | Deudora | Operación |  |
| 1.3.02 | &nbsp;&nbsp;&nbsp;&nbsp;Seguros de largo plazo pagados por anticipado | Específica | Balance · Otros activos | Deudora | Operación |  |
| 1.3.03 | &nbsp;&nbsp;&nbsp;&nbsp;Costos de implementación y puesta en marcha | Específica | Balance · Otros activos | Deudora | Inversión |  |
| **2** | **PASIVOS** | Grupo | | | | |
| **2.1** | &nbsp;&nbsp;**Pasivos corrientes** | Grupo | | | | |
| 2.1.01 | &nbsp;&nbsp;&nbsp;&nbsp;Proveedores de tecnología y servicios | Específica | Balance · Pasivos circulantes | Acreedora | Operación | proveedores |
| **2.1.02** | &nbsp;&nbsp;&nbsp;&nbsp;**Cuentas por pagar** | Grupo | | | | |
| 2.1.02.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;CxP a contratistas y desarrolladores | Específica | Balance · Pasivos circulantes | Acreedora | Operación | proveedores |
| 2.1.02.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Cuentas por pagar a proveedores | Específica | Balance · Pasivos circulantes | Acreedora | Operación | proveedores |
| 2.1.02.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Dividendos por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Financiamiento | dividendos_por_pagar |
| 2.1.03 | &nbsp;&nbsp;&nbsp;&nbsp;Retenciones y tributos por pagar | General | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.03.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Impuesto sobre la renta por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | isr_por_pagar |
| **2.1.04** | &nbsp;&nbsp;&nbsp;&nbsp;**Cuotas obrero-patronales por pagar a la CSS** | Grupo | | | | |
| 2.1.04.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Seguro social por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.04.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Seguro educativo por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.04.03 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Riesgos profesionales por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.04.04 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Impuesto sobre la renta retenido por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| **2.1.05** | &nbsp;&nbsp;&nbsp;&nbsp;**Sueldos y salarios por pagar** | Grupo | | | | |
| 2.1.05.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Vacaciones por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.05.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Décimo tercer mes por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| **2.1.06** | &nbsp;&nbsp;&nbsp;&nbsp;**Tesoro Nacional - ITBMS por pagar** | Grupo | | | | |
| 2.1.06.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Tesoro Nacional - ITBMS 7% | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.07 | &nbsp;&nbsp;&nbsp;&nbsp;Anticipos recibidos de clientes | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| **2.1.08** | &nbsp;&nbsp;&nbsp;&nbsp;**Documentos por pagar** | Grupo | | | | |
| 2.1.08.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Documentos por pagar (préstamo bancario a corto plazo) | Específica | Balance · Pasivos circulantes | Acreedora | Financiamiento | deuda |
| 2.1.09 | &nbsp;&nbsp;&nbsp;&nbsp;Gastos acumulados por pagar | Específica | Balance · Pasivos circulantes | Acreedora | Operación | acumulados |
| 2.1.10 | &nbsp;&nbsp;&nbsp;&nbsp;Porción corriente de la deuda a largo plazo | Específica | Balance · Pasivos circulantes | Acreedora | Financiamiento | deuda |
| **2.2** | &nbsp;&nbsp;**Pasivos no corrientes** | Grupo | | | | |
| 2.2.01 | &nbsp;&nbsp;&nbsp;&nbsp;Préstamos bancarios a largo plazo <br><sub>Altamira: Préstamo bancario a largo plazo</sub> | Específica | Balance · Pasivos a largo plazo | Acreedora | Financiamiento | deuda |
| 2.2.02 | &nbsp;&nbsp;&nbsp;&nbsp;Obligaciones por arrendamientos financieros | Específica | Balance · Pasivos a largo plazo | Acreedora | Financiamiento | deuda |
| 2.2.03 | &nbsp;&nbsp;&nbsp;&nbsp;Provisiones laborales y legales | Específica | Balance · Pasivos a largo plazo | Acreedora | Operación | acumulados |
| 2.2.04 | &nbsp;&nbsp;&nbsp;&nbsp;Bonos por pagar | Específica | Balance · Pasivos a largo plazo | Acreedora | Financiamiento | deuda |
| **3** | **Capital (Patrimonio)** | Grupo | | | | |
| **3.1** | &nbsp;&nbsp;**Capital social** | Grupo | | | | |
| 3.1.01 | &nbsp;&nbsp;&nbsp;&nbsp;Capital común | Específica | Balance · Capital contable | Acreedora | Financiamiento | capital_comun |
| **3.1.05** | &nbsp;&nbsp;&nbsp;&nbsp;**Resultado del ejercicio** | Grupo | | | | |
| 3.1.05.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Utilidad del ejercicio | Específica | Balance · Capital contable | Acreedora | Cierre, sin flujo | resultado_ejercicio |
| 3.1.05.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Pérdida del ejercicio | Específica | Balance · Capital contable | Deudora * | Cierre, sin flujo | resultado_ejercicio |
| 3.2 | &nbsp;&nbsp;Aportes adicionales de socios | General | Balance · Capital contable | Acreedora | Financiamiento | capital_adicional |
| 3.2.01 | &nbsp;&nbsp;&nbsp;&nbsp;Capital pagado en exceso del valor nominal | Específica | Balance · Capital contable | Acreedora | Financiamiento | capital_adicional |
| 3.3 | &nbsp;&nbsp;Reservas legales | Específica | Balance · Capital contable | Acreedora | Sin flujo | reserva_legal |
| **3.4** | &nbsp;&nbsp;**Resultados acumulados** | Grupo | | | | |
| **3.4.01** | &nbsp;&nbsp;&nbsp;&nbsp;**Utilidades o pérdidas acumuladas** | Grupo | | | | |
| 3.4.01.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Utilidades acumuladas <br><sub>Altamira: Utilidades retenidas</sub> | Específica | Balance · Capital contable | Acreedora | Cierre, sin flujo | retenidas |
| 3.4.01.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Pérdidas acumuladas | Específica | Balance · Capital contable | Deudora * | Cierre, sin flujo | retenidas |
| 3.4.02 | &nbsp;&nbsp;&nbsp;&nbsp;Dividendos decretados | Específica | Cierre del patrimonio (dividendos) | Deudora * | Sin flujo | dividendos_declarados |
| **4** | **Ingresos** | Grupo | | | | |
| **4.1** | &nbsp;&nbsp;**Ingresos por desarrollo y gestión de software** | Grupo | | | | |
| 4.1.01 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por desarrollo de software a la medida | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.02 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por implementación de sistemas | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.03 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por proyectos de integración de software | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.04 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por desarrollo de aplicaciones móviles | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.05 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por desarrollo de aplicaciones web | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.06 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por migración y transformación de sistemas | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.1.07 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por proyectos de analítica de datos | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| **4.2** | &nbsp;&nbsp;**Ingresos por servicios recurrentes de TI** | Grupo | | | | |
| 4.2.01 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por soporte y mantenimiento de software | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.2.02 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por administración de infraestructura tecnológica | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.2.03 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por servicios de ciberseguridad | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.2.04 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por servicios de computación en la nube | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| **4.3** | &nbsp;&nbsp;**Otros ingresos** | Grupo | | | | |
| 4.3.01 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por licenciamiento y suscripciones | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.3.02 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos por capacitación tecnológica | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.3.03 | &nbsp;&nbsp;&nbsp;&nbsp;Recuperación de costos | Específica | Resultados · Ingresos no operativos | Acreedora | Parte de la utilidad |  |
| 4.3.04 | &nbsp;&nbsp;&nbsp;&nbsp;Ingresos financieros | Específica | Resultados · Ingresos no operativos | Acreedora | Parte de la utilidad | ingreso_financiero |
| **4.4** | &nbsp;&nbsp;**Ventas de productos** | Grupo | | | | |
| 4.4.01 | &nbsp;&nbsp;&nbsp;&nbsp;Ventas brutas | Específica | Resultados · Ingresos operativos | Acreedora | Parte de la utilidad | ventas_brutas |
| 4.4.02 | &nbsp;&nbsp;&nbsp;&nbsp;Devoluciones y descuentos sobre ventas | Específica | Resultados · Devoluciones y descuentos | Deudora * | Parte de la utilidad | devoluciones |
| **5** | **Costos** | Grupo | | | | |
| **5.1** | &nbsp;&nbsp;**Costos directos de desarrollo de software** | Grupo | | | | |
| 5.1.01 | &nbsp;&nbsp;&nbsp;&nbsp;Remuneraciones de desarrolladores | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.02 | &nbsp;&nbsp;&nbsp;&nbsp;Remuneraciones de analistas de sistemas | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.03 | &nbsp;&nbsp;&nbsp;&nbsp;Remuneraciones de diseñadores UX/UI | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.04 | &nbsp;&nbsp;&nbsp;&nbsp;Servicios de programación contratados | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.05 | &nbsp;&nbsp;&nbsp;&nbsp;Licencias de desarrollo utilizadas en proyectos | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.06 | &nbsp;&nbsp;&nbsp;&nbsp;Servicios de nube imputables a proyectos | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.1.07 | &nbsp;&nbsp;&nbsp;&nbsp;Herramientas tecnológicas imputables a proyectos | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| **5.2** | &nbsp;&nbsp;**Costos directos de implementación** | Grupo | | | | |
| **5.2.01** | &nbsp;&nbsp;&nbsp;&nbsp;**Mano de obra directa de implementación** | Grupo | | | | |
| 5.2.01.01 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Ingenieros de implementación | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.2.01.02 | &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Técnicos de soporte de proyectos | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.2.02 | &nbsp;&nbsp;&nbsp;&nbsp;Horas extras del personal de proyectos | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.2.03 | &nbsp;&nbsp;&nbsp;&nbsp;Cargas sociales de mano de obra directa | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| **5.3** | &nbsp;&nbsp;**Costos indirectos de tecnología** | Grupo | | | | |
| 5.3.01 | &nbsp;&nbsp;&nbsp;&nbsp;Infraestructura cloud y hosting | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.02 | &nbsp;&nbsp;&nbsp;&nbsp;Licencias y herramientas de software | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.03 | &nbsp;&nbsp;&nbsp;&nbsp;Mantenimiento de equipos y servidores | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.04 | &nbsp;&nbsp;&nbsp;&nbsp;Depreciación de equipos tecnológicos de producción | Específica | Resultados · Costo de ventas | Deudora | Ajuste no monetario | depreciacion |
| 5.3.05 | &nbsp;&nbsp;&nbsp;&nbsp;Energía eléctrica del centro de operaciones | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.06 | &nbsp;&nbsp;&nbsp;&nbsp;Conectividad e internet de operación | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.07 | &nbsp;&nbsp;&nbsp;&nbsp;Seguridad física y lógica de infraestructura | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.08 | &nbsp;&nbsp;&nbsp;&nbsp;Seguros de infraestructura tecnológica | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.09 | &nbsp;&nbsp;&nbsp;&nbsp;Consumibles y periféricos de operación | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| 5.3.10 | &nbsp;&nbsp;&nbsp;&nbsp;Servicios de respaldo y continuidad operativa | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad |  |
| **5.4** | &nbsp;&nbsp;**Costos industriales** | Grupo | | | | |
| 5.4.01 | &nbsp;&nbsp;&nbsp;&nbsp;Costo de materiales | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad | materiales |
| 5.4.02 | &nbsp;&nbsp;&nbsp;&nbsp;Costos indirectos de fabricación | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad | costos_indirectos |
| 5.4.03 | &nbsp;&nbsp;&nbsp;&nbsp;Mano de obra directa | Específica | Resultados · Costo de ventas | Deudora | Parte de la utilidad | mano_obra |
| **6** | **Gastos** | Grupo | | | | |
| **6.1** | &nbsp;&nbsp;**Gastos administrativos** | Grupo | | | | |
| 6.1.01 | &nbsp;&nbsp;&nbsp;&nbsp;Sueldos administrativos | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | sueldos |
| 6.1.02 | &nbsp;&nbsp;&nbsp;&nbsp;Honorarios profesionales administrativos <br><sub>Altamira: Honorarios profesionales</sub> | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | honorarios |
| 6.1.03 | &nbsp;&nbsp;&nbsp;&nbsp;Alquiler de oficinas <br><sub>Altamira: Arrendamientos</sub> | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | arrendamientos |
| 6.1.04 | &nbsp;&nbsp;&nbsp;&nbsp;Servicios públicos y telecomunicaciones administrativas <br><sub>Altamira: Servicios públicos</sub> | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | servicios |
| 6.1.05 | &nbsp;&nbsp;&nbsp;&nbsp;Papelería y útiles de oficina | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.1.06 | &nbsp;&nbsp;&nbsp;&nbsp;Software administrativo y contable | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.1.07 | &nbsp;&nbsp;&nbsp;&nbsp;Depreciación y amortización de activos administrativos | Específica | Resultados · Gastos de operación | Deudora | Ajuste no monetario | depreciacion_amortizacion |
| 6.1.08 | &nbsp;&nbsp;&nbsp;&nbsp;Mantenimiento de oficinas | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.1.09 | &nbsp;&nbsp;&nbsp;&nbsp;Gasto por amortización de intangibles | Específica | Resultados · Gastos de operación | Deudora | Ajuste no monetario | amortizacion |
| 6.1.10 | &nbsp;&nbsp;&nbsp;&nbsp;Gasto por depreciación | Específica | Resultados · Gastos de operación | Deudora | Ajuste no monetario | depreciacion |
| 6.1.11 | &nbsp;&nbsp;&nbsp;&nbsp;Mantenimiento | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | mantenimiento |
| 6.1.12 | &nbsp;&nbsp;&nbsp;&nbsp;Otros gastos generales | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | otros_gastos |
| 6.1.13 | &nbsp;&nbsp;&nbsp;&nbsp;Seguros | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | seguros |
| **6.2** | &nbsp;&nbsp;**Gastos de ventas y comercialización** | Grupo | | | | |
| 6.2.01 | &nbsp;&nbsp;&nbsp;&nbsp;Publicidad y mercadeo digital <br><sub>Altamira: Publicidad y mercadeo</sub> | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | publicidad |
| 6.2.02 | &nbsp;&nbsp;&nbsp;&nbsp;Gastos de propuestas y licitaciones tecnológicas | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.2.03 | &nbsp;&nbsp;&nbsp;&nbsp;Demostraciones y pruebas de concepto | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.2.04 | &nbsp;&nbsp;&nbsp;&nbsp;Viáticos comerciales | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.2.05 | &nbsp;&nbsp;&nbsp;&nbsp;Fletes y distribución | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | fletes |
| 6.2.06 | &nbsp;&nbsp;&nbsp;&nbsp;Sueldos y comisiones de ventas | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad | sueldos_ventas |
| **6.3** | &nbsp;&nbsp;**Gastos financieros** | Grupo | | | | |
| 6.3.01 | &nbsp;&nbsp;&nbsp;&nbsp;Intereses por préstamos bancarios <br><sub>Altamira: Gastos por intereses</sub> | Específica | Resultados · Gastos no operativos | Deudora | Parte de la utilidad | intereses |
| 6.3.02 | &nbsp;&nbsp;&nbsp;&nbsp;Comisiones y gastos bancarios | Específica | Resultados · Gastos no operativos | Deudora | Parte de la utilidad |  |
| 6.3.03 | &nbsp;&nbsp;&nbsp;&nbsp;Gastos por arrendamientos financieros | Específica | Resultados · Gastos no operativos | Deudora | Parte de la utilidad |  |
| **6.4** | &nbsp;&nbsp;**Gastos fiscales y legales** | Grupo | | | | |
| 6.4.01 | &nbsp;&nbsp;&nbsp;&nbsp;Multas y recargos fiscales | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.4.02 | &nbsp;&nbsp;&nbsp;&nbsp;Asesoría legal, fiscal y corporativa | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.4.03 | &nbsp;&nbsp;&nbsp;&nbsp;Tasas y derechos legales | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.4.04 | &nbsp;&nbsp;&nbsp;&nbsp;Impuesto sobre la renta del periodo | Específica | Resultados · Impuesto sobre la renta | Deudora | Parte de la utilidad | isr_gasto |
| **6.5** | &nbsp;&nbsp;**Servicios básicos** | Grupo | | | | |
| 6.5.01 | &nbsp;&nbsp;&nbsp;&nbsp;Agua | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.5.02 | &nbsp;&nbsp;&nbsp;&nbsp;Energía eléctrica | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.5.03 | &nbsp;&nbsp;&nbsp;&nbsp;Telefonía e internet | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| **6.6** | &nbsp;&nbsp;**Gastos asociados al ITBMS** | Grupo | | | | |
| 6.6.01 | &nbsp;&nbsp;&nbsp;&nbsp;ITBMS no acreditable por adquisición de bienes | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.6.02 | &nbsp;&nbsp;&nbsp;&nbsp;ITBMS no acreditable por prestación de servicios | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.6.03 | &nbsp;&nbsp;&nbsp;&nbsp;ITBMS no acreditable en importaciones | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| 6.6.04 | &nbsp;&nbsp;&nbsp;&nbsp;Ajustes y regularizaciones de ITBMS | Específica | Resultados · Gastos de operación | Deudora | Parte de la utilidad |  |
| **6.7** | &nbsp;&nbsp;**Pérdidas extraordinarias** | Grupo | | | | |
| 6.7.01 | &nbsp;&nbsp;&nbsp;&nbsp;Pérdidas extraordinarias | Específica | Resultados · Gastos no operativos | Deudora | Parte de la utilidad | perdidas |

## Cuentas con criterio que conviene confirmar

Ninguna es un error de clasificación: son decisiones de criterio contable que el catálogo toma de una manera y otra persona podría tomar de otra.

- **1.3.01, 1.3.02 y 1.3.03 (Activo diferido):** los dos primeros van a flujo de *operación* y el tercero a *inversión*. Si los tres son costos capitalizados del mismo tipo, conviene que usen el mismo tratamiento.
- **1.1.12 Valores negociables:** es activo circulante pero su flujo es de *inversión*. Es el tratamiento habitual, solo que el rubro y el flujo apuntan a lados distintos.
- **4.3.01 y 4.3.02** (licencias y capacitación, dentro de *Otros ingresos*) se tratan como ingresos **operativos**, mientras que 4.3.03 y 4.3.04 son **no operativos**. Es coherente con el giro, pero el nombre del grupo (4.3 Otros ingresos) puede confundir.
- **6.1.07, 6.1.09 y 6.1.10:** tres cuentas de gasto de depreciación y amortización que se solapan (una combinada y dos separadas). Todas son *ajuste no monetario*, así que no se duplica si se usa una sola, pero sí si se capturan varias para el mismo gasto.
- **Cuentas con nombre casi igual:** 6.1.08 y 6.1.11 (mantenimiento), 6.1.04 y 6.5.03 (telecomunicaciones), 6.1.13 y 5.3.08 (seguros), 5.2.01 y 5.4.03 (mano de obra directa), 1.1.01.03 y 1.1.02.* (caja y bancos). Comparten rubro, así que no cambian los totales, pero conviene decidir cuál se usa para evitar capturar el mismo dato en dos.
- **6.4.01 Multas y recargos fiscales:** se trata como gasto operativo. Algunos criterios lo llevan a no operativo.
- **2.1.03 y 3.2 (cuentas generales):** su alcance de saldo es *propio*: el saldo de la cuenta general **no** incluye a sus subcuentas y los dos se suman.
