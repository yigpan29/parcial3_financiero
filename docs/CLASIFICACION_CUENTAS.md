# Clasificacion vigente de las cuentas del catalogo

Generado desde los seeds corregidos v2.0 del proyecto, no desde la base activa. Incluye 192 cuentas: 43 grupos, 2 generales y 147 especificas. La guia completa esta en [GUIA_CLASIFICACION_CUENTAS.md](GUIA_CLASIFICACION_CUENTAS.md).

| Codigo | Cuenta | Tipo | Rubro | Naturaleza | Contracuenta | Tratamiento de flujo | Etiquetas | Revision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | ACTIVOS | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1 | Activos Corriente | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.01 | Caja y equivalentes de efectivo | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.01.01 | Caja general | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.01.02 | Caja chica | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.01.03 | Caja y bancos | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.02 | Bancos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.02.01 | Banco - cuenta corriente operativa | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.02.02 | Banco - cuenta para proyectos | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.02.03 | Cuenta bancaria de nómina | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.02.04 | Cuenta bancaria de inversiones | Cuenta específica | Activos circulantes | deudora | No | Conciliación de efectivo | caja | No |
| 1.1.03 | Cuentas por cobrar a clientes (Altamira: Cuentas por cobrar comerciales) | Cuenta específica | Activos circulantes | deudora | No | Operación | cxc | No |
| 1.1.04 | Cuentas por cobrar | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.04.01 | CxC por desarrollo de software | Cuenta específica | Activos circulantes | deudora | No | Operación | cxc | No |
| 1.1.04.02 | CxC por servicios de soporte y mantenimiento | Cuenta específica | Activos circulantes | deudora | No | Operación | cxc | No |
| 1.1.04.03 | Retenciones y saldos a favor por cobrar | Cuenta específica | Activos circulantes | deudora | No | Operación | Sin etiquetas | No |
| 1.1.05 | Inventarios y suministros tecnológicos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.05.01 | Inventario de equipos informáticos | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.05.02 | Inventario de repuestos y periféricos | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.05.03 | Inventario de licencias y medios de software | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.06 | Anticipos a proveedores | Cuenta específica | Activos circulantes | deudora | No | Operación | anticipos | No |
| 1.1.07 | Gastos pagados por anticipado | Cuenta específica | Activos circulantes | deudora | No | Operación | anticipos | No |
| 1.1.08 | Seguros pagados por anticipado | Cuenta específica | Activos circulantes | deudora | No | Operación | anticipos | No |
| 1.1.09 | Servicios en la nube pagados por anticipado | Cuenta específica | Activos circulantes | deudora | No | Operación | anticipos | No |
| 1.1.10 | Estimación para cuentas incobrables | Cuenta específica | Activos circulantes | acreedora | Si | Operación | contra_cxc | No |
| 1.1.11 | Inventarios industriales | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.1.11.01 | Inventario de materia prima | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.11.02 | Inventario de productos en proceso | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.11.03 | Inventario de productos terminados | Cuenta específica | Activos circulantes | deudora | No | Operación | inventario | No |
| 1.1.12 | Valores negociables | Cuenta específica | Activos circulantes | deudora | No | Inversión | valores_negociables | No |
| 1.2 | Activos no corriente | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.2.01 | Terrenos | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.02 | Edificios y mejoras (Altamira: Edificios) | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.03 | Mobiliario y equipo de oficina | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.04 | Equipos tecnológicos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.2.04.01 | Computadoras y estaciones de trabajo | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.04.02 | Servidores y equipos de red | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.05 | Vehículos (Altamira: Equipo de transporte) | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.06 | Equipos de comunicación | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.07 | Propiedad y equipo en arrendamiento financiero | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.08 | Activos por derecho de uso | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.2.09 | Proyectos de software en desarrollo | Cuenta específica | Otros activos | deudora | No | Inversión | intangibles_brutos | No |
| 1.2.10 | Licencias de software de largo plazo (Altamira: Activos intangibles (software y licencias)) | Cuenta específica | Otros activos | deudora | No | Inversión | intangibles_brutos | No |
| 1.2.11 | Depreciación y amortización acumulada | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.2.11.01 | Depreciación acumulada de mobiliario y oficina | Cuenta específica | Activos fijos | acreedora | Si | Sin flujo propio | depreciacion_acumulada | No |
| 1.2.11.02 | Depreciación acumulada de equipos tecnológicos | Cuenta específica | Activos fijos | acreedora | Si | Sin flujo propio | depreciacion_acumulada | No |
| 1.2.11.03 | Depreciación acumulada de servidores y redes | Cuenta específica | Activos fijos | acreedora | Si | Sin flujo propio | depreciacion_acumulada | No |
| 1.2.11.04 | Amortización acumulada de licencias y software (Altamira: Amortización acumulada de intangibles) | Cuenta específica | Otros activos | acreedora | Si | Sin flujo propio | amortizacion_acumulada | No |
| 1.2.11.05 | Depreciación acumulada | Cuenta específica | Activos fijos | acreedora | Si | Sin flujo propio | depreciacion_acumulada | No |
| 1.2.12 | Inversiones a largo plazo | Cuenta específica | Otros activos | deudora | No | Inversión | inversion_largo | No |
| 1.2.13 | Maquinaria y equipo | Cuenta específica | Activos fijos | deudora | No | Inversión | activo_fijo_bruto | No |
| 1.3 | Activo diferido | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 1.3.01 | Gastos preoperativos | Cuenta específica | Otros activos | deudora | No | Operación | Sin etiquetas | No |
| 1.3.02 | Seguros de largo plazo pagados por anticipado | Cuenta específica | Otros activos | deudora | No | Operación | anticipos | No |
| 1.3.03 | Costos de implementación y puesta en marcha | Cuenta específica | Otros activos | deudora | No | Inversión | Sin etiquetas | No |
| 2 | PASIVOS | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1 | Pasivos corrientes | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.01 | Proveedores de tecnología y servicios | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | proveedores | No |
| 2.1.02 | Cuentas por pagar | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.02.01 | CxP a contratistas y desarrolladores | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | proveedores | No |
| 2.1.02.02 | Cuentas por pagar a proveedores | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | proveedores | No |
| 2.1.02.03 | Dividendos por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Financiamiento | dividendos_por_pagar | No |
| 2.1.03 | Retenciones y tributos por pagar | Cuenta general | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.03.01 | Impuesto sobre la renta por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | isr_por_pagar | No |
| 2.1.03.02 | Impuesto sobre la renta retenido por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.04 | Cuotas obrero-patronales por pagar a la CSS | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.04.01 | Seguro social por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.04.02 | Seguro educativo por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.04.03 | Riesgos profesionales por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.05 | Sueldos y salarios por pagar | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.05.01 | Vacaciones por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.05.02 | Décimo tercer mes por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.06 | Tesoro Nacional - ITBMS por pagar | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.06.01 | Tesoro Nacional - ITBMS 7% | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.07 | Anticipos recibidos de clientes | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.08 | Documentos por pagar | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.1.08.01 | Documentos por pagar (préstamo bancario a corto plazo) | Cuenta específica | Pasivos circulantes | acreedora | No | Financiamiento | deuda | No |
| 2.1.09 | Gastos acumulados por pagar | Cuenta específica | Pasivos circulantes | acreedora | No | Operación | acumulados | No |
| 2.1.10 | Porción corriente de la deuda a largo plazo | Cuenta específica | Pasivos circulantes | acreedora | No | Financiamiento | deuda | No |
| 2.2 | Pasivos no corrientes | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 2.2.01 | Préstamos bancarios a largo plazo (Altamira: Préstamo bancario a largo plazo) | Cuenta específica | Pasivos a largo plazo | acreedora | No | Financiamiento | deuda | No |
| 2.2.02 | Obligaciones por arrendamientos financieros | Cuenta específica | Pasivos a largo plazo | acreedora | No | Financiamiento | deuda | No |
| 2.2.03 | Provisiones laborales y legales | Cuenta específica | Pasivos a largo plazo | acreedora | No | Operación | acumulados | No |
| 2.2.04 | Bonos por pagar | Cuenta específica | Pasivos a largo plazo | acreedora | No | Financiamiento | deuda | No |
| 3 | Capital (Patrimonio) | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 3.1 | Capital social | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 3.1.01 | Capital común | Cuenta específica | Capital contable | acreedora | No | Financiamiento | capital_comun | No |
| 3.1.05 | Resultado del ejercicio | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 3.1.05.01 | Utilidad del ejercicio | Cuenta específica | Capital contable | acreedora | No | Cierre sin flujo directo | resultado_ejercicio | No |
| 3.1.05.02 | Pérdida del ejercicio | Cuenta específica | Capital contable | deudora | Si | Cierre sin flujo directo | resultado_ejercicio | No |
| 3.2 | Aportes adicionales de socios | Cuenta general | Capital contable | acreedora | No | Financiamiento | capital_adicional | No |
| 3.2.01 | Capital pagado en exceso del valor nominal | Cuenta específica | Capital contable | acreedora | No | Financiamiento | capital_adicional | No |
| 3.3 | Reservas legales | Cuenta específica | Capital contable | acreedora | No | Sin flujo propio | reserva_legal | No |
| 3.4 | Resultados acumulados | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 3.4.01 | Utilidades o pérdidas acumuladas | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 3.4.01.01 | Utilidades acumuladas (Altamira: Utilidades retenidas) | Cuenta específica | Capital contable | acreedora | No | Cierre sin flujo directo | retenidas | No |
| 3.4.01.02 | Pérdidas acumuladas | Cuenta específica | Capital contable | deudora | Si | Cierre sin flujo directo | retenidas | No |
| 3.4.02 | Dividendos decretados | Cuenta específica | Movimientos de cierre del patrimonio | deudora | Si | Sin flujo propio | dividendos_declarados | No |
| 4 | Ingresos | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 4.1 | Ingresos por desarrollo y gestión de software | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 4.1.01 | Ingresos por desarrollo de software a la medida | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.02 | Ingresos por implementación de sistemas | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.03 | Ingresos por proyectos de integración de software | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.04 | Ingresos por desarrollo de aplicaciones móviles | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.05 | Ingresos por desarrollo de aplicaciones web | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.06 | Ingresos por migración y transformación de sistemas | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.1.07 | Ingresos por proyectos de analítica de datos | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.2 | Ingresos por servicios recurrentes de TI | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 4.2.01 | Ingresos por soporte y mantenimiento de software | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.2.02 | Ingresos por administración de infraestructura tecnológica | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.2.03 | Ingresos por servicios de ciberseguridad | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.2.04 | Ingresos por servicios de computación en la nube | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.3 | Otros ingresos | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 4.3.01 | Ingresos por licenciamiento y suscripciones | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.3.02 | Ingresos por capacitación tecnológica | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.3.03 | Recuperación de costos | Cuenta específica | Ingresos no operativos | acreedora | No | Integra la utilidad neta | Sin etiquetas | No |
| 4.3.04 | Ingresos financieros | Cuenta específica | Ingresos no operativos | acreedora | No | Integra la utilidad neta | ingreso_financiero | No |
| 4.4 | Ventas de productos | Grupo agrupador | Solo agrupa | acreedora | No aplica | Solo agrupa | Sin etiquetas | No |
| 4.4.01 | Ventas brutas | Cuenta específica | Ingresos operativos | acreedora | No | Integra la utilidad neta | ventas_brutas | No |
| 4.4.02 | Devoluciones y descuentos sobre ventas | Cuenta específica | Devoluciones y descuentos | deudora | Si | Integra la utilidad neta | devoluciones | No |
| 5 | Costos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.1 | Costos directos de desarrollo de software | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.1.01 | Remuneraciones de desarrolladores | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.1.02 | Remuneraciones de analistas de sistemas | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.1.03 | Remuneraciones de diseñadores UX/UI | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.1.04 | Servicios de programación contratados | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 5.1.05 | Licencias de desarrollo utilizadas en proyectos | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 5.1.06 | Servicios de nube imputables a proyectos | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 5.1.07 | Herramientas tecnológicas imputables a proyectos | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 5.2 | Costos directos de implementación | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.2.01 | Mano de obra directa de implementación | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.2.01.01 | Ingenieros de implementación | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.2.01.02 | Técnicos de soporte de proyectos | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.2.02 | Horas extras del personal de proyectos | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.2.03 | Cargas sociales de mano de obra directa | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 5.3 | Costos indirectos de tecnología | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.3.01 | Infraestructura cloud y hosting | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.02 | Licencias y herramientas de software | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.03 | Mantenimiento de equipos y servidores | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.04 | Depreciación de equipos tecnológicos de producción | Cuenta específica | Costo de ventas | deudora | No | Ajuste no monetario | costos_indirectos, depreciacion | No |
| 5.3.05 | Energía eléctrica del centro de operaciones | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.06 | Conectividad e internet de operación | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.07 | Seguridad física y lógica de infraestructura | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.08 | Seguros de infraestructura tecnológica | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.09 | Consumibles y periféricos de operación | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.3.10 | Servicios de respaldo y continuidad operativa | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.4 | Costos industriales | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 5.4.01 | Costo de materiales | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | materiales | No |
| 5.4.02 | Costos indirectos de fabricación | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | costos_indirectos | No |
| 5.4.03 | Mano de obra directa | Cuenta específica | Costo de ventas | deudora | No | Integra la utilidad neta | mano_obra | No |
| 6 | Gastos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.1 | Gastos administrativos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.1.01 | Sueldos administrativos | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | sueldos | No |
| 6.1.02 | Honorarios profesionales administrativos (Altamira: Honorarios profesionales) | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | honorarios | No |
| 6.1.03 | Alquiler de oficinas (Altamira: Arrendamientos) | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | arrendamientos | No |
| 6.1.04 | Servicios públicos y telecomunicaciones administrativas (Altamira: Servicios públicos) | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | servicios | No |
| 6.1.05 | Papelería y útiles de oficina | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.1.06 | Software administrativo y contable | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.1.07 | Depreciación y amortización de activos administrativos | Cuenta específica | Gastos de operación | deudora | No | Ajuste no monetario | depreciacion_amortizacion | No |
| 6.1.08 | Mantenimiento de oficinas | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | mantenimiento | No |
| 6.1.09 | Gasto por amortización de intangibles | Cuenta específica | Gastos de operación | deudora | No | Ajuste no monetario | amortizacion | No |
| 6.1.10 | Gasto por depreciación | Cuenta específica | Gastos de operación | deudora | No | Ajuste no monetario | depreciacion | No |
| 6.1.11 | Mantenimiento | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | mantenimiento | No |
| 6.1.12 | Otros gastos generales | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | otros_gastos | No |
| 6.1.13 | Seguros | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | seguros | No |
| 6.2 | Gastos de ventas y comercialización | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.2.01 | Publicidad y mercadeo digital (Altamira: Publicidad y mercadeo) | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | publicidad | No |
| 6.2.02 | Gastos de propuestas y licitaciones tecnológicas | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.2.03 | Demostraciones y pruebas de concepto | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.2.04 | Viáticos comerciales | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.2.05 | Fletes y distribución | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | fletes | No |
| 6.2.06 | Sueldos y comisiones de ventas | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | sueldos_ventas | No |
| 6.3 | Gastos financieros | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.3.01 | Intereses por préstamos bancarios (Altamira: Gastos por intereses) | Cuenta específica | Gastos y pérdidas no operativos | deudora | No | Integra la utilidad neta | intereses | No |
| 6.3.02 | Comisiones y gastos bancarios | Cuenta específica | Gastos y pérdidas no operativos | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.3.03 | Intereses por arrendamientos financieros | Cuenta específica | Gastos y pérdidas no operativos | deudora | No | Integra la utilidad neta | intereses | No |
| 6.4 | Gastos fiscales y legales | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.4.01 | Multas y recargos fiscales | Cuenta específica | Gastos y pérdidas no operativos | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.4.02 | Asesoría legal, fiscal y corporativa | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.4.03 | Tasas y derechos legales | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.4.04 | Impuesto sobre la renta del periodo | Cuenta específica | Impuesto sobre la renta | deudora | No | Integra la utilidad neta | isr_gasto | No |
| 6.5 | Servicios básicos | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.5.01 | Agua | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | servicios | No |
| 6.5.02 | Energía eléctrica | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | servicios | No |
| 6.5.03 | Telefonía e internet | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | servicios | No |
| 6.6 | Gastos asociados al ITBMS | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.6.01 | ITBMS no acreditable por adquisición de bienes | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.6.02 | ITBMS no acreditable por prestación de servicios | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.6.03 | ITBMS no acreditable en importaciones | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.6.04 | Ajustes y regularizaciones de ITBMS | Cuenta específica | Gastos de operación | deudora | No | Integra la utilidad neta | Sin etiquetas | No |
| 6.7 | Otras pérdidas no operativas | Grupo agrupador | Solo agrupa | deudora | No aplica | Solo agrupa | Sin etiquetas | No |
| 6.7.01 | Otras pérdidas no operativas | Cuenta específica | Gastos y pérdidas no operativos | deudora | No | Integra la utilidad neta | perdidas | No |
