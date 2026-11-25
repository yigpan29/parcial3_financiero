# PRD — Sistema web de análisis financiero

**Versión:** 3.0 | **Estado:** actualización parcial; decisiones pendientes en sección 13 | **Moneda:** USD

## 1. Propósito

Desarrollar una aplicación web que permita capturar, editar, clasificar y analizar estados financieros de forma sencilla, utilizando tablas con celdas editables similares a Excel. Debe resolver íntegramente el parcial 3 de Administración Financiera (Industrias Plásticas Altamira, S.A.) y permitir incorporar nuevas cuentas sin cambiar el código del sistema.

El sistema realizará cálculos automáticos a partir de los datos de entrada, no mediante resultados precargados. El usuario podrá modificar saldos durante la sustentación y observar su impacto inmediatamente.

## 2. Alcance

- Menú principal con acceso a los siete módulos obligatorios y al catálogo contable.
- Datos iniciales: balance 2023, estados y datos de 2024, 50 cuentas de la balanza antes del cierre 2025, datos complementarios y 13 referencias de industria.
- Gestión de cuentas, períodos y escenarios de análisis; comparación de dos períodos consecutivos con datos del período previo para flujo de efectivo.
- Aplicación local ejecutable mediante Docker Compose, con datos persistentes y carga inicial automática.
- Exportación de reportes a Excel (.xlsx) y PDF (.pdf), obligatoria; el sistema web es el medio principal de trabajo.
- Fuera de alcance: facturación, inventario transaccional, asientos diarios, nómina, conexión bancaria, IA y inicio de sesión, autenticación y módulo de respaldo/importación de respaldos.

## 3. Experiencia de usuario (UX)

### 3.1 Navegación

Menú lateral: Inicio, Catálogo de cuentas, Captura de datos, Estado de resultados, Balance general, Flujo de efectivo, Razones financieras, Análisis horizontal y vertical, Indicadores complementarios. Selector de escenario y período visible. Inicio muestra indicadores principales y estado de las conciliaciones.

### 3.2 Tablas tipo hoja de cálculo

Interfaz exclusivamente en modo oscuro, sin selector de tema. Acceso directo sin inicio de sesión.

| Código | Cuenta | Debe 2025 | Haber 2025 | Estado |
|---|---|---:|---:|---|
| 1.2.01 | Terrenos | 650,000.00 | 0.00 | Válida |
| 1.2.02 | Edificios y mejoras | 1,800,000.00 | 0.00 | Válida |
| 6.1.01 | Sueldos administrativos | 566,000.00 | 0.00 | Válida |
| 6.3.01 | Intereses por préstamos bancarios | 214,000.00 | 0.00 | Válida |

- Edición directa con doble clic o teclado; Tab, Enter y flechas; pegado de rangos tabulados desde Excel; selección múltiple (pendiente de confirmación) y corrección de ediciones mediante nuevas modificaciones.
- Agregar fila mediante selector de cuentas existente o creación de cuenta nueva desde la misma pantalla.
- Encabezados fijos, búsqueda, filtros por grupo y ordenación; formato monetario con separador de miles y negativos entre paréntesis.
- Celdas de entrada visualmente diferenciadas de celdas calculadas (solo lectura); mostrar fórmula y origen de datos al seleccionar un resultado.
- Guardado automático al confirmar cada edición válida de celda (o lote válido); recálculo automático de todos los módulos afectados. Mostrar estados guardando, guardado y error; conservar edición fallida para reintentar. No exigir botón Guardar. Persistir borradores descuadrados con alerta, pero impedir marcarlos como validados o emitir reportes definitivos.
- Evitar modales innecesarios; errores junto a la celda y resumen de validación visible. No depender únicamente del color.
- Estado de resultados y balance general permiten editar directamente las partidas individuales vinculadas a una cuenta fuente; guardar en el mismo registro de captura, nunca duplicar datos. Totales, subtotales, ISR y demás resultados derivados son solo lectura. Si una fila agrupa varias cuentas, mostrar el detalle editable. Otros módulos mantienen resultados de solo lectura. Quitar una fila del período exige confirmación y recálculo. Mostrar advertencia ante cualquier conciliación fallida; permitir guardar y visualizar resultados provisionales.

## 4. Catálogo de cuentas y codificación

### RF-01 — Catálogo jerárquico extensible

Fuente: archivo `20260817 - Módulo 0_Cuentas y Codificación(1).xlsx`, hojas Reales, Nominales y Movimiento. Importar códigos como texto, conservando ceros iniciales de cada segmento. Limpiar espacios y puntos finales de encabezados, sin alterar códigos significativos.

| Raíz | Grupo | Naturaleza habitual | Estado |
|---|---|---|---|
| 1 | Activos | Deudora | Balance |
| 2 | Pasivos | Acreedora | Balance |
| 3 | Capital (Patrimonio) | Acreedora | Balance |
| 4 | Ingresos | Acreedora | Resultados |
| 5 | Costos | Deudora | Resultados |
| 6 | Gastos | Deudora | Resultados |

Subgrupos del catálogo: 1.1 corriente, 1.2 no corriente, 1.3 diferido; 2.1 corriente y 2.2 no corriente; 3.1 capital social, 3.2 aportes adicionales, 3.3 reservas, 3.4 resultados acumulados; 4.1–4.4 ingresos; 5.1–5.4 costos; 6.1–6.6 y 6.10 gastos. La codificación vigente del catálogo es la del mapeo v3 (`backend/seed/mapeo_catalogo_actualizado_v3.json`): respeta las 154 cuentas del Excel original con su código, agrega 35 cuentas del caso y ordena todo numérica y jerárquicamente por cada segmento, de modo que 6.10 va después de 6.6 y no entre 6.1 y 6.2. El grupo 5.4 se llama Costos industriales y los bonos por pagar usan 2.2.04.

El catálogo original está orientado a software. Mantener sus códigos y crear grupos o cuentas industriales donde corresponda, sin reutilizar un código existente para un concepto distinto. Usar exclusivamente los mapeos del anexo B para el caso inicial. Los códigos de extensión son propuestas, no códigos oficiales del Excel.

### RF-01B — Cuentas generales y específicas (mapeo v3)

El caso Altamira presenta muchas de sus cuentas de manera general, sin especificar su
composición, de modo que **no es obligatorio utilizar el último nivel de codificación**.
El sistema admite saldos tanto en cuentas generales como en cuentas específicas, siempre
que tengan un tratamiento financiero definido. Se distinguen tres tipos:

- **Grupo agrupador:** solo agrupa, no recibe saldos (`1.1`, `1.1.01`, `1.2.11`, `2.2`,
  `4.4`, `5.2.01`, `5.4`, `6.10`).
- **Cuenta general:** admite saldo directo y conserva sus subcuentas disponibles. Tener
  subcuentas **no** la vuelve inválida. Son `2.1.03` Retenciones y tributos por pagar y
  `3.2` Aportes adicionales de socios.
- **Cuenta específica:** admite saldo directo y no tiene subcuentas, como `1.1.03`
  Cuentas por cobrar a clientes o `1.1.01.03` Caja y bancos.

El caso usa los dos niveles: `1.1.03` recibe el saldo general de cuentas por cobrar
comerciales sin desglosarlo, mientras que caja y bancos, la depreciación acumulada y la
mano de obra directa se registran en las subcuentas específicas `1.1.01.03`, `1.2.11.05` y
`5.4.03`. La depreciación acumulada y la amortización acumulada (`1.2.11.04`) son cuentas
hermanas con rubros independientes.

Las cuentas generales se incorporan a los cálculos según su propia configuración
financiera; no se asume que todas sus subcuentas compartan ese tratamiento.

**Doble contabilización.** Cada cuenta general declara el alcance de su saldo propio:
`propio` (no incluye a las subcuentas: ambos importes se suman una sola vez),
`incluye_subcuentas` (el saldo general ya las contiene, así que quedan fuera de la
agregación) o `indeterminado`. Cuando no se puede determinar, el panel de validación lo
advierte y pide aclaración, **sin eliminar ni modificar importes en silencio**. El
tratamiento aplica en la captura y en toda la agregación de los módulos.

**Los dos nombres.** El nombre principal es el del catálogo original del Excel. Cuando el
nombre usado en Altamira es distinto, se muestra debajo con tipografía secundaria, más
pequeña y de menor énfasis. Si coinciden, se muestra solo uno. Ambos nombres son la misma
cuenta contable y no generan registros financieros independientes; la búsqueda acepta el
código, el nombre original y el nombre de Altamira. La presentación se aplica en el
catálogo, la captura, el balance general, el estado de resultados y las demás tablas donde
aparezcan cuentas individuales.

**Aceptación:** registrar el saldo general de cuentas por cobrar comerciales directamente
en `1.1.03`; comprobar que `1.2.11.05` y `1.2.11.04` suman cada uno una
sola vez; ver el aviso de posible duplicidad cuando el alcance no está declarado y
confirmar que ningún importe cambió; buscar `1.2.05` por «Vehículos» y por «Equipo de
transporte» y obtener una única cuenta.

### RF-01A — Agregar cuentas desde catálogo o crear una nueva (obligatorio)

Desde Captura de datos, el botón **+ Agregar cuenta** ofrece dos opciones:

1. **Seleccionar del catálogo:** abrir un buscador con todas las cuentas imputables de las hojas Reales y Nominales del Excel original, además de las cuentas personalizadas ya registradas. Buscar por código o nombre, filtrar por grupo y seleccionar una o varias cuentas. Mostrar código, nombre y clasificación; indicar cuáles ya están agregadas al período. Al confirmar, incorporar filas a la tabla editable, sin duplicar cuentas ni asignar saldos ficticios. El usuario ingresa Debe/Haber o saldo según el período.
2. **Crear cuenta nueva:** ingresar manualmente código y nombre. Detectar automáticamente la jerarquía, padre, naturaleza habitual y rubro a partir del catálogo. Mostrar una vista previa y solicitar únicamente los datos adicionales indispensables si no se pueden deducir (por ejemplo contracuenta, tratamiento de flujo o etiqueta financiera). Validar en frontend y backend según RF-02. Guardar en el catálogo persistente y agregar inmediatamente la fila al período seleccionado; quedará disponible para otros períodos y escenarios.

El catálogo es independiente de las cuentas incorporadas a cada período: cargar una cuenta del Excel al catálogo no implica agregarla automáticamente a la balanza ni generar un saldo. Los encabezados de grupo se muestran para navegación pero no se pueden seleccionar como cuentas con saldo; las cuentas generales sí aparecen en el buscador, porque admiten saldo directo aunque tengan subcuentas (RF-01B). Mantener origen (Excel original, extensión Altamira o personalizada) y código normalizado; no modificar el Excel fuente. No exigir subir el Excel nuevamente: Docker carga el catálogo completo desde los datos seed derivados de las hojas Reales y Nominales; Movimiento sirve de referencia para naturaleza y Registro ITBMS no es un catálogo adicional.

**Aceptación:** con una base nueva, buscar una cuenta del Excel que no esté en el período, seleccionarla y editar su saldo; impedir incorporarla dos veces al mismo período; crear una cuenta con código y nombre válidos, verificar su clasificación, guardarla y encontrarla luego en el buscador de otro período. Si el código ya existe, ofrecer seleccionar esa cuenta en vez de crear otra. Rechazar códigos inválidos y padres inexistentes sin crear registros parciales. Las nuevas filas participan automáticamente en los cálculos pertinentes y sobreviven al reinicio de Docker.

### RF-02 — Crear y validar cuentas

Sugerencia confirmada: al introducir una raíz o prefijo de grupo existente (por ejemplo `6`, Gastos), mostrar su clasificación y sugerir el siguiente código hijo disponible del grupo seleccionado. Buscar el mayor segmento numérico de sus hijos directos y sumar uno; conservar el formato del catálogo. El orden es numérico, no alfabético: en el grupo 6 el último hijo es 6.10 y la sugerencia es 6.11. Si no hay hijos, comenzar en 1 (o 01 según nivel). Los códigos que quedaron libres por la recodificación se ofrecen aparte, como huecos del grupo, y nunca se reutilizan de forma automática: pertenecieron a otra cuenta. Permitir edición manual; validar nuevamente en servidor y rechazar colisiones concurrentes. Si el prefijo es una raíz con subgrupos, mostrar los subgrupos para elegir el destino. La creación de padres inexistentes sigue pendiente.

Campos: código, nombre, padre, tipo (grupo o imputable), naturaleza, contracuenta, rubro financiero, tratamiento de flujo de efectivo, etiquetas de indicadores, activo/inactivo. El código determina raíz y jerarquía; el mapeo específico determina su tratamiento financiero. No inferir todos los indicadores únicamente del prefijo.

Reglas:
- Formato canónico propuesto: raíz 1–6, segundo segmento de uno o dos dígitos, segmentos posteriores de dos dígitos; al menos dos niveles para cuentas imputables. Ejemplo `1.1.05.04`. Normalizar espacios exteriores; rechazar segmentos vacíos o caracteres inválidos. Los ejemplos abreviados de la hoja Registro ITBMS no deben importarse como otro catálogo; si se admiten, resolver equivalencias explícitas sin colisiones.
- Unicidad de código normalizado; el padre debe existir y admitir subcuentas, sea un grupo agrupador o una cuenta general; impedir ciclos y cuentas bajo raíces incorrectas.
- No permitir saldos en grupos agrupadores. Una cuenta general sí admite saldo directo con subcuentas (RF-01B). Para que una cuenta específica acepte subcuentas hay que convertirla en cuenta general de forma explícita, lo que conserva su saldo directo: no se crean subcuentas innecesarias solo para poder capturar un importe, ni se convierte la cuenta padre en silencio.
- Naturaleza derivada por defecto, con excepciones registradas: depreciación y amortización acumuladas, estimación de incobrables y devoluciones de ventas; dividendos decretados reducen patrimonio y no son gastos.
- Clasificación consistente con el grupo: activo corriente/no corriente, activo fijo/otros activos, pasivo corriente/no corriente, patrimonio, ingresos, costos, gastos operativos/no operativos e ISR. Las cuentas de activo no corriente requieren distinguir activos fijos, intangibles e inversiones.
- Etiquetas financieras obligatorias cuando corresponda: caja, valores negociables, CxC, inventario, intereses, arrendamientos, depreciación, amortización, dividendos, impuestos, etc. No duplicar un importe por tener varias etiquetas.
- Avisar saldo contrario a naturaleza; permitir solo excepciones justificadas. Rechazar importe negativo en Debe/Haber, texto no numérico y ambos lados positivos para un mismo saldo neto de balanza.
- No borrar cuentas con historial; desactivar y conservar relaciones. No modificar código de una cuenta usada sin migración auditada. La recodificación del catálogo se hace por identidad contable de la cuenta del caso, nunca por reemplazo global de códigos: varios códigos anteriores se reutilizan con otro significado. Los importes no se modifican, solo la cuenta a la que apuntan, y cada movimiento queda en la bitácora de auditoría.

**Aceptación:** crear una cuenta de inventario válida y comprobar que cambia inventario, activos, razones y flujo aplicables; rechazar código duplicado, padre inexistente, raíz incorrecta y clasificación incompatible. La validación se realiza también en backend.

## 5. Requisitos funcionales: siete módulos

### RF-03 — Módulo 1: captura de datos

- Botón **+ Agregar cuenta** con selector del catálogo y creación manual por código y nombre (RF-01A).
- Tablas editables por período: 2023 balance, 2024 cuentas de resultados y balance de cierre, 2025 balanza antes del cierre; permitir nuevos períodos y nuevos renglones.
- Mostrar ISR automático de solo lectura; capturar acciones, días comerciales, ventas a crédito, dividendos declarados, unidades y precios por producto, precio de mercado por acción opcional, referencias de industria y movimientos complementarios necesarios.
- Validar Debe = Haber cuando el origen sea balanza; validar Activos = Pasivos + Patrimonio después del cierre. Mostrar diferencia exacta y alertas por datos faltantes.
- Distinguir dato faltante de cero; no completar silenciosamente una cuenta omitida. Para períodos comparados, declarar ausencia confirmada como cero.
- Importación CSV/XLSX opcional propuesta: previsualizar, mapear columnas por código, validar filas y confirmar lote atómico; nunca sobrescribir sin confirmación.

**Aceptación:** las 50 cuentas originales suman 20,116,250 por lado; al cambiar un saldo se actualiza la diferencia y las salidas sin exigir reingreso.

### RF-04 — Módulo 2: estado de resultados

Calcular por cuenta y rubro para 2024 y 2025: ventas netas = ventas brutas − devoluciones; costo de ventas = suma de costos; utilidad bruta = ventas netas − costo; gastos de operación = suma de gastos operativos; UAII = utilidad bruta − gastos operativos; UAI = UAII + ingresos no operativos − intereses − otras pérdidas/gastos no operativos; ISR = UAI × tasa (para utilidad positiva en el caso); utilidad neta = UAI − ISR; UPA = utilidad neta / acciones comunes. Si hay pérdidas, la política fiscal sigue pendiente (propuesta: ISR cero sin crédito fiscal).

El ISR de los seeds se conserva como referencia histórica inmutable. El ISR efectivo de todos los módulos y de la balanza de trabajo es exclusivamente el calculado automáticamente al 25%; no admitir edición por UI ni API, ni botón de corrección manual. Si difiere de la referencia original, mostrar aviso con importe original, calculado y diferencia; recalcular Debe/Haber y conciliaciones con el ISR efectivo, sin ajustar otras cuentas silenciosamente. No sumar ISR dos veces. La tasa 25% queda fija para el caso. Esta implementación distingue la referencia del saldo derivado.

**Aceptación:** reproducir utilidad neta 2024 de 458,250 y UPA 2.29; calcular 2025 UAI 278,000, ISR 69,500 y utilidad neta 208,500.

### RF-05 — Módulo 3: balance general

Comparativo 2024/2025 con activos circulantes, activos fijos netos, otros activos, pasivos circulantes, pasivos a largo plazo y capital contable. Restar contracuentas del rubro correspondiente. Conciliar utilidades retenidas: saldo inicial + utilidad neta − dividendos declarados. En balanzas antes de cierre, calcular patrimonio de cierre sin alterar la balanza; en balances ya cerrados no repetir el cierre.

**Aceptación:** 2024 activos y pasivos + patrimonio 6,985,250; retenidas 1,976,250. 2025 retenidas calculadas 2,101,750. Mostrar alerta ante descuadre.

### RF-06 — Módulo 4: flujo de efectivo indirecto

- Operación = utilidad neta + depreciación + amortización + otros ajustes no monetarios válidos − incrementos de activos operativos + incrementos de pasivos operativos. CxC netas de estimación; evitar sumar la estimación nuevamente. Inventarios y anticipos operativos; excluir caja, valores negociables, deuda y dividendos por pagar.
- Inversión = cobros − pagos por activos fijos, intangibles, valores negociables e inversiones a largo plazo. Para Altamira 2025 no hay ventas ni bajas: usar cambios en costos brutos para compras. Si otros escenarios tienen bajas o movimientos no monetarios, solicitar datos de movimientos y no inferir compras solo del saldo.
- Financiamiento = cobros por deuda/capital − pagos de deuda y dividendos. Considerar deuda de largo plazo y porción corriente conjuntamente para evitar duplicar reclasificaciones. Dividendos pagados = declarados + dividendos por pagar iniciales − finales.
- Efectivo inicial + operación + inversión + financiamiento = efectivo final (solo Caja y bancos). No crear ajustes artificiales para cuadrar.
- FCL según el parcial = flujo de operación − compras de activos fijos − dividendos pagados.

**Aceptación:** reproducir 2024: operación 734,250; inversión −330,000; financiamiento −277,000; aumento de caja 127,250; FCL 227,250. Calcular y conciliar 2025; advertir si faltan movimientos.

### RF-07 — Módulo 5: 13 razones financieras

Usar saldos finales, CxC netas, ventas netas y año comercial 360 días como pide el parcial. La rotación de inventarios usa ventas netas conforme a la instrucción expresa del enunciado. Las 13 fórmulas siguientes están confirmadas por el usuario; no usar fórmulas alternativas. Los porcentajes se almacenan como fracciones y se multiplican por 100 al presentar.

| Categoría | Razón | Fórmula | Industria | Unidad |
|---|---|---|---:|---|
| Rentabilidad | Margen | (UN / ventas netas) × 100 | 4.5 | % |
| Rentabilidad | ROA | (UN / activos totales) × 100 | 5.5 | % |
| Rentabilidad | ROE | (UN / patrimonio) × 100 | 11.5 | % |
| Utilización de activos | Rotación CxC | ventas netas a crédito / CxC netas | 8 | veces |
| Utilización de activos | PPC | CxC netas / (ventas netas a crédito / días) | 45 | días |
| Utilización de activos | Rotación inventario | ventas netas / inventario | 7 | veces |
| Utilización de activos | Rotación activos fijos | ventas netas / activos fijos netos | 2.4 | veces |
| Utilización de activos | Rotación activos totales | ventas netas / activos totales | 1.25 | veces |
| Liquidez | Circulante | activos corrientes / pasivos corrientes | 1.9 | veces |
| Liquidez | Rápida | (activos corrientes − inventarios) / pasivos corrientes | 1.1 | veces |
| Utilización de deudas | Deudas/activos | (pasivos totales / activos totales) × 100 | 50 | % |
| Utilización de deudas | Interés ganado | UAII / intereses | 4.5 | veces |
| Utilización de deudas | Cobertura cargos fijos | (UAII + arrendamientos) / (intereses + arrendamientos) | 3 | veces |

Mostrar 2024, 2025, industria, diferencia y tendencia. Semáforo confirmado: favorable si iguala o mejora referencia; amarillo hasta 10% de desviación relativa desfavorable; rojo si supera 10%; gris si no calculable. Menor es favorable para PPC y deuda/activos, mayor para las demás, como comparación orientativa y no diagnóstico absoluto. Comentario automático por categoría basado en resultados y tendencia, sin IA. Mostrar fórmula, sustitución y unidad.

Du Pont: ROA = margen × rotación activos; ROE = ROA / (1 − pasivos/activos). Trabajar con fracciones internas, mostrar porcentajes al final.

**Aceptación:** 13 razones por ambos años, comparación y semáforo; una modificación de CxC actualiza PPC y rotación sin tocar fórmulas; división por cero retorna N/D con motivo.

### RF-08 — Módulo 6: análisis horizontal y vertical

Horizontal por cada cuenta y subtotal de resultados y balance: variación absoluta = 2025 − 2024; variación porcentual = variación absoluta / 2024 × 100. El usuario confirma calcular ambas variaciones. Con base cero, relativa N/D con explicación (división entre cero), absoluta visible. Con base negativa, la política porcentual queda pendiente de confirmación; propuesta previa: N/D con monto visible. Con base positiva, calcular relativa incluso si el cambio es negativo o cero. Vertical: cada partida / ventas netas (resultados), o / activos totales (balance), ×100, en ambos años. No sumar indiscriminadamente subtotales y cuentas. Presentar signos coherentes y leyenda. Dos gráficos mínimos: ventas/utilidad por período y composición financiera o variaciones relevantes. Filtros por estado y grupo.

**Aceptación:** cada cuenta nueva aparece en ambos análisis; fórmulas se actualizan; gráficos reflejan los mismos datos que las tablas.

### RF-09 — Módulo 7: indicadores complementarios

| Indicador | Regla de cálculo / presentación |
|---|---|
| Escudo fiscal | (depreciación + amortización) × ISR; escenario sin esos gastos: recalcular utilidad e ISR y retirar los ajustes no monetarios del flujo; mantener demás variables constantes. |
| Costo después de impuestos | Intereses y arrendamientos por separado y total: gasto × (1 − ISR), bajo deducibilidad y aprovechamiento fiscal. |
| Valor en libros y P/U | Patrimonio común / acciones; UPA; DPA = dividendos declarados / acciones; P/U = precio de mercado / UPA. Precio no suministrado: N/D hasta capturarlo; no usar valor nominal como precio. |
| Ventas por producto | Unidades × precio, participación sobre total; comparar suma con ventas brutas y mostrar diferencia. |
| UN vs. flujo operativo | Flujo operativo − UN para ambos años; mostrar puente completo y tres ajustes de capital de trabajo de mayor magnitud absoluta, con signo. |
| Du Pont descompuesto | Sustitución secuencial margen, rotación, multiplicador patrimonial: R0=m0×r0×e0; R1=m1×r0×e0; R2=m1×r1×e0; R3=m1×r1×e1. Efectos R1−R0, R2−R1, R3−R2; suma = cambio ROE. Mostrar orden y puntos porcentuales. |
| Costo de política de crédito | (PPC real − PPC industria) × ventas diarias a crédito; si negativo, identificar liberación de efectivo en vez de costo adicional. |

**Aceptación:** siete indicadores calculados y trazables; las ventas por producto iniciales suman 9,540,000; el escudo fiscal 2025 es 106,500.

## 6. Funcionalidades transversales

- RF-10 Escenarios: conservar caso base y duplicarlo para demostraciones; cambios aislados; restablecimiento confirmado y exportación de datos.
- RF-11 Trazabilidad: mostrar fórmula, cuentas fuente, versión de cálculo y fecha; registrar cambios de cuenta/saldo/parametrización.
- RF-12 Validación global: panel con estado de balanza, balance, retenidas, caja, ISR y ventas; no ocultar resultados provisionales, marcarlos como tales.
- RF-13 Exportación obligatoria: cada módulo exporta tablas y reportes a XLSX y PDF con período, fórmulas o resultados pertinentes y alertas de provisionalidad. No incluir respaldo completo ni importación de respaldos.

## 7. Arquitectura técnica propuesta

Monolito modular con frontend React + TypeScript + Vite (tabla editable), backend FastAPI + Python (motor financiero) y PostgreSQL. Recharts para gráficos. No requiere claves API ni servicios externos. Una vez instaladas las imágenes y dependencias, funciona sin internet: empaquetar fuentes, librerías, estilos y recursos localmente; no usar CDN. Stack confirmado. Backend como fuente única de verdad; el frontend nunca almacena resultados definitivos calculados independientemente. Usar Decimal en Python y NUMERIC(18,2) para montos; precisión superior para ratios, redondear solo al presentar; mostrar dos decimales en importes, porcentajes y razones. Operaciones monetarias con tolerancia de conciliación de un centavo.

### Modelo de datos

| Entidad | Campos principales |
|---|---|
| accounts | id, code único, name, parent_id, is_group, nature, contra, report_bucket, cashflow_bucket, active |
| account_tags | account_id, tag |
| scenarios | id, name, source_id, is_base |
| periods | id, scenario_id, year, input_type, tax_rate, shares, commercial_days, credit_sales_fraction, market_price |
| balances | period_id, account_id, debit, credit o saldo normalizado; único por cuenta/período |
| products_sales | period_id, product, quantity, unit_price |
| industry_benchmarks | period_id, ratio_key, value |
| cashflow_movements | period_id, account_id, movement_type, amount, cash/noncash |
| audit_log | entidad, id, valor anterior/nuevo, fecha |

Dividendos y demás datos que estén en balanza se vinculan a sus cuentas; si se suministran como dato complementario evitar duplicación. Restricciones de integridad y transacciones en backend.

### API propuesta

`GET/POST /accounts`, `PATCH /accounts/{id}`, `GET/POST /scenarios`, `POST /scenarios/{id}/clone`, `GET /periods/{id}/balances`, `PUT /periods/{id}/balances` (lote), `PUT /periods/{id}/parameters`, `POST /analysis/preview` (borrador), `GET /analysis/{scenario_id}?base=2024&target=2025`, `GET /health`. Respuestas de validación incluyen código, fila, campo y mensaje.

## 8. Docker y carga automática de datos (obligatorio)

Estructura propuesta:

```text
project/
  compose.yaml
  .env.example
  frontend/Dockerfile
  backend/Dockerfile
  backend/app/
  backend/migrations/
  backend/seed/
    catalog_original.json
    catalog_altamira.json
    balances_2023.json
    statements_2024.json
    trial_balance_2025.json
    parameters.json
    industry.json
  tests/
  README.md
```

Servicios Compose: `db` (PostgreSQL con volumen nombrado y healthcheck), `init` (migraciones y seed), `api` (espera finalización exitosa de init), `web` (interfaz). El servicio init debe cargar automáticamente los datos al levantar el entorno, no depender de pasos manuales. Los archivos seed se versionan y se generan directamente de los anexos A–E de este PRD; no almacenar resultados calculados como entradas. Los estados 2024 de referencia se conservan aparte como fixtures de validación.

```bash
docker compose up --build -d
# consultar carga inicial
docker compose logs init
# detener sin perder datos
docker compose down
```

- Seed transaccional e idempotente: insertar catálogo completo (incluidas cuentas no utilizadas por Altamira) y escenario base solo si no existen; migraciones versionadas; reiniciar no duplica cuentas ni sobrescribe ediciones.
- Validar códigos, relaciones, número de cuentas (50 en 2025), sumas Debe/Haber y parámetros antes de confirmar la carga. Fallar con mensaje claro si un dato es inválido.
- Base de datos persistente incluso al reiniciar contenedores; no publicar puerto DB innecesariamente; credenciales mediante variables de entorno.
- Botón Restablecer datos originales de Altamira, con confirmación explícita y carga desde seeds inmutables; ejecutar en transacción y nunca borrar el volumen completo. No alterar otros datos ajenos al caso. El alcance de escenarios y otras empresas sigue pendiente.
- Aceptación: en una máquina con Docker instalado, un solo comando inicia el sistema con datos listos; abrir `http://localhost:8080` (puerto propuesto); reiniciar conserva ediciones; segunda inicialización no duplica registros.

## 9. Requisitos no funcionales

- Usabilidad: editar datos sin escribir fórmulas; navegación clara, errores en español y tablas accesibles con teclado.
- Rendimiento objetivo: recálculo de caso base en menos de 1 segundo en entorno local típico; medir en pruebas, no prometer sin medir.
- Integridad: validación backend, transacciones, datos monetarios exactos, sin NaN/infinito; N/D si falta denominador o información.
- Seguridad: consultas parametrizadas, validación de importaciones y límites de tamaño; uso local por defecto.
- Mantenibilidad: motor financiero separado de UI y persistencia, fórmulas unitarias, mapeos declarativos de cuentas.

## 10. Plan de pruebas y criterios de entrega

| ID | Prueba | Resultado esperado |
|---|---|---|
| T01 | Docker en base vacía | Carga completa, 50 cuentas 2025 |
| T02 | Reinicio | Persistencia sin duplicados |
| T03 | Balanza original 2025 | Debe/Haber 20,116,250 |
| T04 | Cambiar un saldo sin contrapartida | Alerta y reporte provisional |
| T05 | Código válido nuevo | Clasificación y agregación correctas |
| T06 | Código duplicado o padre inválido | Rechazo UI y API |
| T07 | Contracuenta | Reduce el rubro sin doble contabilización |
| T08 | Balance 2024 | Total 6,985,250 y patrimonio 3,376,250 |
| T09 | Resultados 2024 | UN 458,250; UPA 2.29 |
| T10 | Resultados 2025 | UN 208,500; ISR 69,500 |
| T11 | Retenidas 2025 | 2,101,750 |
| T12 | Flujo 2024 | Operación 734,250; caja final 437,250; FCL 227,250 |
| T13 | Flujo 2025 | Caja final 337,750; cambio −99,500; conciliación cero |
| T14 | Razones | 13 por año y Du Pont consistente |
| T15 | Base horizontal cero/negativa | N/D porcentaje si base cero; base negativa pendiente; monto visible |
| T16 | Precio de mercado ausente | P/U N/D |
| T17 | Ventas por producto | 9,540,000; diferencia cero |
| T18 | Du Pont descompuesto | Suma de efectos igual al cambio de ROE |
| T19 | Pegar rango con una fila inválida | Errores identificados; no guardar lote parcial |
| T20 | Clonar escenario y editar | Caso base intacto |
| T21 | Nueva cuenta con impacto en flujo | Clasificación específica y conciliación consistente |
| T23 | Seleccionar cuenta del Excel no usada en el período | Fila editable sin duplicados ni saldo inventado |
| T24 | Crear cuenta por código y nombre | Clasificación validada, fila agregada y cuenta disponible en otros períodos tras reiniciar |
| T25 | Seleccionar grupo o cuenta ya agregada | Grupo no imputable bloqueado; duplicado impedido |
| T22 | Cambiar intereses durante demo | Recalcular UAII/UAI según tratamiento, ISR, UN y coberturas; UAII no cambia por intereses |

Pruebas unitarias (Pytest), integración API/DB y E2E (Playwright). Validar las referencias 2024 de las páginas 2–5 contra cálculos, no contra valores escritos a mano en reportes.

## 11. Orden de implementación

1. Docker, migraciones, catálogo, mapeo de las 50 cuentas y seed verificado.
2. Captura tabular, validaciones, persistencia y escenarios.
3. Motor de resultados, balance y flujo; pruebas de conciliación.
4. Razones, análisis horizontal/vertical, gráficos e indicadores complementarios.
5. UX, pruebas integrales, documentación y demostración.

## 12. Entregables y definición de terminado

- Repositorio ejecutable con Docker Compose, menú principal y siete módulos completos.
- README con inicio, carga, restablecimiento y reinicio; manual de usuario máximo 3 páginas.
- Informe ejecutivo máximo 6 páginas: diagnóstico, recomendaciones y siete preguntas de sección 4 (inversión/financiamiento y FCL, costo histórico, utilidad vs caja, categorías de razones, calidad de utilidades, decisión crediticia y Du Pont).
- Sustentación máximo 10 minutos y preparación para preguntas máximo 7 minutos; todos los integrantes pueden editar datos y explicar el efecto.
- Entrega de documentación: 30 de noviembre de 2026 antes de las 18:00 según enunciado. La fecha del segundo grupo contiene una inconsistencia en el PDF y debe confirmarse con el docente.
- Cumplimiento de pruebas obligatorias, ningún resultado financiero digitado manualmente y trazabilidad de cada fórmula.

## 13. Registro de decisiones y pendientes

Fuentes: PDF del parcial páginas 1–8, Excel original hojas Reales y Nominales, fórmulas de las 13 razones y respuestas del usuario. Esta revisión conserva los anexos del v2.0 y no constituye una aprobación final. Las reglas heredadas sobre puntos pendientes son propuestas provisionales, no decisiones confirmadas. No cerrar esos puntos por inferencia.

### 13.1 Confirmadas (22 de 42)

| Número original | Decisión |
|---|---|
| 2 | Sugerir código siguiente a partir de raíz/grupo y permitir ingreso manual. |
| 8–10 | Autoguardado, recálculo automático y edición directa de cuentas en resultados y balance; cálculos bloqueados. |
| 12–13 | Guardar descuadres con alerta; confirmar eliminación de fila. |
| 16 | ISR calculado al 25%, no editable; avisar diferencias con referencia. |
| 18 | Resuelto por la decisión 16: no botón de edición del ISR. |
| 19–20 | Semáforo 10%, N/D y explicación ante división por cero. |
| 25–26 | Comentarios automáticos por reglas y dos decimales. |
| 32 | Restablecer Altamira desde seeds con confirmación. |
| 34–38 | Sin login ni módulo de respaldo; exportación Excel y PDF; solo modo oscuro. |
| 39–42 | Carga inicial Docker; seeds inmutables, cambios persistentes; stack confirmado; operación offline tras instalación. |

Las 13 fórmulas están confirmadas adicionalmente. En el punto 21 está confirmado que se calculan variación absoluta y relativa, pero no el tratamiento de base negativa.

### 13.2 Pendientes (20 de 42, incluida respuesta parcial)

| Número original | Pregunta pendiente | Propuesta heredada, no confirmada |
|---|---|---|
| 1 | ¿Crear grupos padre inexistentes? | Rechazar hasta que exista un grupo válido. |
| 3 | ¿Pedir clasificación adicional si código insuficiente? | Sí, solo lo indispensable. |
| 4 | ¿Ofrecer selección de cuenta cuando código duplicado? | Sí. |
| 5 | ¿Modificar nombre/código existente? | Proteger cuentas con historial. |
| 6 | ¿Eliminar sin historial y desactivar con historial? | Sí. |
| 7 | ¿Selección múltiple del catálogo? | Sí. |
| 11 | ¿Pegar rangos desde Excel? | Sí. |
| 14 | ¿Celda vacía equivale a cero o pendiente? | Respuesta «sí» no distingue opciones; propuesta: pendiente. |
| 15 | ¿Importes no negativos en Debe/Haber? | Sí, usar lado contable correspondiente. |
| 17 | ¿ISR cero si hay pérdidas? | Sí, sin crédito fiscal. |
| 21 | ¿Variación relativa con base negativa? | N/D; base cero ya resuelta por división entre cero. |
| 22 | ¿Cuenta ausente equivale a cero en período completo? | Solo ausencia confirmada. |
| 23 | ¿Precio de mercado editable para P/U? | Sí; N/D si falta. |
| 24 | ¿Registrar movimientos complementarios de flujo? | Sí. |
| 27 | ¿Solo Altamira u otras empresas? | Otras empresas como extensión. |
| 28 | ¿Agregar años nuevos? | Sí. |
| 29 | ¿Copiar cuentas del año anterior sin importes? | Sí. |
| 30 | ¿Cargar retenidas iniciales del cierre anterior? | Sí. |
| 31 | ¿Duplicar escenarios? | Sí, aislados. |
| 33 | ¿Editar referencias de industria? | Sí. |

No se recibió respuesta a las preguntas de retenidas ni escenarios, aunque fueron copiadas en el mensaje. Las propuestas anteriores pueden orientar el diseño, pero deben confirmarse antes de declarar la especificación cerrada.

### 13.3 Aceptación de los cambios confirmados

- T26: editar una cuenta desde balance/resultados y verificar que captura, reportes y PostgreSQL reflejen el mismo dato automáticamente; reiniciar y comprobar persistencia.
- T27: cambiar intereses y verificar ISR calculado, aviso de diferencia respecto al seed y rechazo de PATCH directo al ISR. El motor no modifica caja ni otras cuentas para cuadrar.
- T28: introducir prefijo 6, mostrar Gastos, sugerir código disponible y permitir reemplazo manual válido; comprobar unicidad en API.
- T29: quitar una fila, cancelar y comprobar que no cambia; confirmar y verificar recálculo.
- T30: modificar un saldo, provocar descuadre y comprobar guardado, alerta y resultados provisionales.
- T31: exportar cada módulo a XLSX/PDF y comprobar alertas y dos decimales.
- T32: restablecer caso desde seeds con confirmación; verificar que los seeds no cambian y que reiniciar no restablece automáticamente.
- T33: ejecutar offline con imágenes instaladas, verificar ausencia de login y tema exclusivamente oscuro.

Precio de mercado no suministrado: no inventarlo. Los anexos contienen datos de carga, no resultados a fijar en código. No se ha construido ni probado el software.

## 14. Anexo A — Catálogo completo original (seed obligatorio)

Cada fila de las hojas Reales y Nominales con código y nombre está incluida. Los códigos originales se conservan en `codigo_fuente`; el código canónico elimina espacios y puntos finales. Importar todas las filas, incluso las que no usa Altamira. `grupo` se determina por existencia de descendientes. No importar los ejemplos de asientos de Registro ITBMS como cuentas nuevas. Las naturalezas de Movimiento: activos, costos y gastos deudores; pasivos, capital e ingresos acreedores; excepciones por contracuenta.

```csv
codigo,nombre,hoja,fila_excel,codigo_fuente,tipo
1,ACTIVOS,Reales,4,1,grupo
2,PASIVOS,Reales,4,2,grupo
1.1,Activos Corriente,Reales,5,1.1,grupo
2.1,Pasivos corrientes,Reales,5,2.1.,grupo
1.1.01,Caja y equivalentes de efectivo,Reales,6,1.1.01,grupo
2.1.01,Proveedores de tecnología y servicios,Reales,6,2.1.01,imputable
1.1.01.01,Caja general,Reales,7,1.1.01.01,imputable
2.1.02,Cuentas por pagar,Reales,7,2.1.02,grupo
1.1.01.02,Caja chica,Reales,8,1.1.01.02,imputable
2.1.02.01,CxP a contratistas y desarrolladores,Reales,8,2.1.02.01,imputable
1.1.02,Bancos,Reales,9,1.1.02,grupo
2.1.03,Retenciones y tributos por pagar,Reales,9,2.1.03,imputable
1.1.02.01,Banco - cuenta corriente operativa,Reales,10,1.1.02.01,imputable
2.1.04,Cuotas obrero-patronales por pagar a la CSS,Reales,10,2.1.04,grupo
1.1.02.02,Banco - cuenta para proyectos,Reales,11,1.1.02.02,imputable
2.1.04.01,Seguro social por pagar,Reales,11,2.1.04.01,imputable
1.1.02.03,Cuenta bancaria de nómina,Reales,12,1.1.02.03,imputable
2.1.04.02,Seguro educativo por pagar,Reales,12,2.1.04.02,imputable
1.1.02.04,Cuenta bancaria de inversiones,Reales,13,1.1.02.04,imputable
2.1.04.03,Riesgos profesionales por pagar,Reales,13,2.1.04.03,imputable
1.1.03,Cuentas por cobrar a clientes,Reales,14,1.1.03,imputable
2.1.04.04,Impuesto sobre la renta retenido por pagar,Reales,14,2.1.04.04,imputable
1.1.04,Cuentas por cobrar,Reales,15,1.1.04,grupo
2.1.05,Sueldos y salarios por pagar,Reales,15,2.1.05,grupo
1.1.04.01,CxC por desarrollo de software,Reales,16,1.1.04.01,imputable
2.1.05.01,Vacaciones por pagar,Reales,16,2.1.05.01,imputable
1.1.04.02,CxC por servicios de soporte y mantenimiento,Reales,17,1.1.04.02,imputable
2.1.05.02,Décimo tercer mes por pagar,Reales,17,2.1.05.02,imputable
1.1.04.03,Retenciones y saldos a favor por cobrar,Reales,18,1.1.04.03,imputable
2.1.06,Tesoro Nacional - ITBMS por pagar,Reales,18,2.1.06,grupo
1.1.05,Inventarios y suministros tecnológicos,Reales,19,1.1.05,grupo
2.1.06.01,Tesoro Nacional - ITBMS 7%,Reales,19,2.1.06.01,imputable
1.1.05.01,Inventario de equipos informáticos,Reales,20,1.1.05.01,imputable
2.1.07,Anticipos recibidos de clientes,Reales,20,2.1.07,imputable
1.1.05.02,Inventario de repuestos y periféricos,Reales,21,1.1.05.02,imputable
1.1.05.03,Inventario de licencias y medios de software,Reales,22,1.1.05.03,imputable
2.2,Pasivos no corrientes,Reales,22,2.2.,grupo
1.1.06,Anticipos a proveedores,Reales,23,1.1.06,imputable
2.2.01,Préstamos bancarios a largo plazo,Reales,23,2.2.01,imputable
1.1.07,Gastos pagados por anticipado,Reales,24,1.1.07,imputable
2.2.02,Obligaciones por arrendamientos financieros,Reales,24,2.2.02,imputable
1.1.08,Seguros pagados por anticipado,Reales,25,1.1.08,imputable
2.2.03,Provisiones laborales y legales,Reales,25,2.2.03,imputable
1.1.09,Servicios en la nube pagados por anticipado,Reales,26,1.1.09,imputable
3,Capital (Patrimonio),Reales,28,3,grupo
1.2,Activos no corriente,Reales,29,1.2,grupo
3.1,Capital social,Reales,29,3.1,grupo
1.2.01,Terrenos,Reales,30,1.2.01,imputable
3.2,Aportes adicionales de socios,Reales,30,3.2,imputable
1.2.02,Edificios y mejoras,Reales,31,1.2.02,imputable
3.3,Reservas legales,Reales,31,3.3,imputable
1.2.03,Mobiliario y equipo de oficina,Reales,32,1.2.03,imputable
3.4,Resultados acumulados,Reales,32,3.4,grupo
1.2.04,Equipos tecnológicos,Reales,33,1.2.04,grupo
3.4.01,Utilidades o pérdidas acumuladas,Reales,33,3.4.01,grupo
1.2.04.01,Computadoras y estaciones de trabajo,Reales,34,1.2.04.01,imputable
3.4.01.01,Utilidades acumuladas,Reales,34,3.4.01.01,imputable
1.2.04.02,Servidores y equipos de red,Reales,35,1.2.04.02,imputable
3.4.01.02,Pérdidas acumuladas,Reales,35,3.4.01.02,imputable
1.2.05,Vehículos,Reales,36,1.2.05,imputable
3.1.05,Resultado del ejercicio,Reales,36,3.1.05,grupo
1.2.06,Equipos de comunicación,Reales,37,1.2.06,imputable
3.1.05.01,Utilidad del ejercicio,Reales,37,3.1.05.01,imputable
1.2.07,Propiedad y equipo en arrendamiento financiero,Reales,38,1.2.07,imputable
3.1.05.02,Pérdida del ejercicio,Reales,38,3.1.05.02,imputable
1.2.08,Activos por derecho de uso,Reales,39,1.2.08,imputable
1.2.09,Proyectos de software en desarrollo,Reales,40,1.2.09,imputable
1.2.10,Licencias de software de largo plazo,Reales,41,1.2.10,imputable
1.2.11,Depreciación y amortización acumulada,Reales,42,1.2.11,grupo
1.2.11.01,Depreciación acumulada de mobiliario y oficina,Reales,43,1.2.11.01,imputable
1.2.11.02,Depreciación acumulada de equipos tecnológicos,Reales,44,1.2.11.02,imputable
1.2.11.03,Depreciación acumulada de servidores y redes,Reales,45,1.2.11.03,imputable
1.2.11.04,Amortización acumulada de licencias y software,Reales,46,1.2.11.04,imputable
1.3,Activo diferido,Reales,48,1.3,grupo
1.3.01,Gastos preoperativos,Reales,49,1.3.01,imputable
1.3.02,Seguros de largo plazo pagados por anticipado,Reales,50,1.3.02,imputable
1.3.03,Costos de implementación y puesta en marcha,Reales,51,1.3.03,imputable
4,Ingresos,Nominales,4,4,grupo
5,Costos,Nominales,4,5,grupo
4.1,Ingresos por desarrollo y gestión de software,Nominales,5,4.1.,grupo
5.1,Costos directos de desarrollo de software,Nominales,5,5.1.,grupo
4.1.01,Ingresos por desarrollo de software a la medida,Nominales,6,4.1.01,imputable
5.1.01,Remuneraciones de desarrolladores,Nominales,6,5.1.01,imputable
4.1.02,Ingresos por implementación de sistemas,Nominales,7,4.1.02,imputable
5.1.02,Remuneraciones de analistas de sistemas,Nominales,7,5.1.02,imputable
4.1.03,Ingresos por proyectos de integración de software,Nominales,8,4.1.03,imputable
5.1.03,Remuneraciones de diseñadores UX/UI,Nominales,8,5.1.03,imputable
4.1.04,Ingresos por desarrollo de aplicaciones móviles,Nominales,9,4.1.04,imputable
5.1.04,Servicios de programación contratados,Nominales,9,5.1.04,imputable
4.1.05,Ingresos por desarrollo de aplicaciones web,Nominales,10,4.1.05,imputable
5.1.05,Licencias de desarrollo utilizadas en proyectos,Nominales,10,5.1.05 ,imputable
4.1.06,Ingresos por migración y transformación de sistemas,Nominales,11,4.1.06,imputable
5.1.06,Servicios de nube imputables a proyectos,Nominales,11,5.1.06,imputable
4.1.07,Ingresos por proyectos de analítica de datos,Nominales,12,4.1.07,imputable
5.1.07,Herramientas tecnológicas imputables a proyectos,Nominales,12,5.1.07,imputable
4.2,Ingresos por servicios recurrentes de TI,Nominales,14,4.2.,grupo
5.2,Costos directos de implementación,Nominales,14,5.2.,grupo
4.2.01,Ingresos por soporte y mantenimiento de software,Nominales,15,4.2.01,imputable
5.2.01,Mano de obra directa de implementación,Nominales,15,5.2.01,grupo
4.2.02,Ingresos por administración de infraestructura tecnológica,Nominales,16,4.2.02,imputable
5.2.01.01,Ingenieros de implementación,Nominales,16,5.2.01.01,imputable
4.2.03,Ingresos por servicios de ciberseguridad,Nominales,17,4.2.03,imputable
5.2.01.02,Técnicos de soporte de proyectos,Nominales,17,5.2.01.02,imputable
4.2.04,Ingresos por servicios de computación en la nube,Nominales,18,4.2.04,imputable
5.2.02,Horas extras del personal de proyectos,Nominales,18,5.2.02,imputable
5.2.03,Cargas sociales de mano de obra directa,Nominales,19,5.2.03,imputable
4.3,Otros ingresos,Nominales,20,4.3.,grupo
4.3.01,Ingresos por licenciamiento y suscripciones,Nominales,21,4.3.01,imputable
5.3,Costos indirectos de tecnología,Nominales,21,5.3.,grupo
4.3.02,Ingresos por capacitación tecnológica,Nominales,22,4.3.02,imputable
5.3.01,Infraestructura cloud y hosting,Nominales,22,5.3.01,imputable
4.3.03,Recuperación de costos,Nominales,23,4.3.03,imputable
5.3.02,Licencias y herramientas de software,Nominales,23,5.3.02,imputable
4.3.04,Ingresos financieros,Nominales,24,4.3.04,imputable
5.3.03,Mantenimiento de equipos y servidores,Nominales,24,5.3.03,imputable
5.3.04,Depreciación de equipos tecnológicos de producción,Nominales,25,5.3.04,imputable
5.3.05,Energía eléctrica del centro de operaciones,Nominales,26,5.3.05,imputable
5.3.06,Conectividad e internet de operación,Nominales,27,5.3.06,imputable
5.3.07,Seguridad física y lógica de infraestructura,Nominales,28,5.3.07,imputable
5.3.08,Seguros de infraestructura tecnológica,Nominales,29,5.3.08,imputable
5.3.09,Consumibles y periféricos de operación,Nominales,30,5.3.09,imputable
5.3.10,Servicios de respaldo y continuidad operativa,Nominales,31,5.3.10,imputable
6,Gastos,Nominales,34,6,grupo
6.1,Gastos administrativos,Nominales,35,6.1,grupo
6.1.01,Sueldos administrativos,Nominales,36,6.1.01,imputable
6.1.02,Honorarios profesionales administrativos,Nominales,37,6.1.02,imputable
6.1.03,Alquiler de oficinas,Nominales,38,6.1.03,imputable
6.1.04,Servicios públicos y telecomunicaciones administrativas,Nominales,39,6.1.04,imputable
6.1.05,Papelería y útiles de oficina,Nominales,40,6.1.05,imputable
6.1.06,Software administrativo y contable,Nominales,41,6.1.06,imputable
6.1.07,Depreciación y amortización de activos administrativos,Nominales,42,6.1.07,imputable
6.1.08,Mantenimiento de oficinas,Nominales,43,6.1.08,imputable
6.2,Gastos de ventas y comercialización,Nominales,45,6.2.,grupo
6.2.01,Publicidad y mercadeo digital,Nominales,46,6.2.01 ,imputable
6.2.02,Gastos de propuestas y licitaciones tecnológicas,Nominales,47,6.2.02,imputable
6.2.03,Demostraciones y pruebas de concepto,Nominales,48,6.2.03,imputable
6.2.04,Viáticos comerciales,Nominales,49,6.2.04,imputable
6.3,Gastos financieros,Nominales,51,6.3.,grupo
6.3.01,Intereses por préstamos bancarios,Nominales,52,6.3.01,imputable
6.3.02,Comisiones y gastos bancarios,Nominales,53,6.3.02 ,imputable
6.3.03,Gastos por arrendamientos financieros,Nominales,54,6.3.03,imputable
6.4,Gastos fiscales y legales,Nominales,56,6.4.,grupo
6.4.01,Multas y recargos fiscales,Nominales,57,6.4.01,imputable
6.4.02,"Asesoría legal, fiscal y corporativa",Nominales,58,6.4.02,imputable
6.4.03,Tasas y derechos legales,Nominales,59,6.4.03,imputable
6.5,Servicios básicos,Nominales,61,6.5.,grupo
6.5.01,Agua,Nominales,62,6.5.01,imputable
6.5.02,Energía eléctrica,Nominales,63,6.5.02,imputable
6.5.03,Telefonía e internet,Nominales,64,6.5.03,imputable
6.6,Gastos asociados al ITBMS,Nominales,66,6.6.,grupo
6.6.01,ITBMS no acreditable por adquisición de bienes,Nominales,67,6.6.01,imputable
6.6.02,ITBMS no acreditable por prestación de servicios,Nominales,68,6.6.02,imputable
6.6.03,ITBMS no acreditable en importaciones,Nominales,69,6.6.03,imputable
6.6.04,Ajustes y regularizaciones de ITBMS,Nominales,70,6.6.04,imputable
```

## 15. Anexo B — Mapeo definitivo del caso Altamira y datos de entrada

> **Enmienda (mapeo v3).** Los códigos de este anexo fueron la propuesta inicial. La
> codificación vigente es la del mapeo v3, en
> `backend/seed/mapeo_catalogo_actualizado_v3.json`, y es la que usan los seeds, la base de
> datos y los reportes. **Los importes y los nombres del caso no cambian**: solo cambia el
> código que los referencia, y los resultados financieros son idénticos antes y después
> (sección 7 del encargo de recodificación y `tests/test_catalogo_v3.py`).
>
> 23 de las 50 cuentas del caso cambiaron de código. Seis códigos anteriores se reutilizan
> con otro significado (`1.1.10`, `1.2.12`, `1.2.13`, `2.1.10`, `2.1.12` y `6.2.06`), por lo
> que la migración se hace por identidad contable y **nunca por reemplazo global de
> códigos**.
>
> | # | Cuenta del caso | Código del anexo B | Código vigente | Operación |
> |---|---|---|---|---|
> | 1 | Activos intangibles (software y licencias) | `1.2.12` | `1.2.10` | fusión |
> | 2 | Amortización acumulada de intangibles | `1.2.11.05` | `1.2.11.04` | fusión |
> | 3 | Arrendamientos | `6.1.09` | `6.1.03` | fusión |
> | 5 | Caja y bancos | `1.1.10` | `1.1.01` | fusión |
> | 7 | Capital pagado en exceso del valor nominal | `3.2` | `3.2.01` | separación |
> | 11 | Cuentas por pagar a proveedores | `2.1.08` | `2.1.02.02` | renumeración |
> | 12 | Depreciación acumulada | `1.2.11.06` | `1.2.11` | fusión |
> | 15 | Dividendos por pagar | `2.1.09` | `2.1.02.03` | renumeración |
> | 16 | Documentos por pagar (préstamo bancario a corto plazo) | `2.1.10` | `2.1.09.01` | renumeración |
> | 19 | Estimación para cuentas incobrables | `1.1.11` | `1.1.10` | renumeración |
> | 23 | Gastos acumulados por pagar | `2.1.11` | `2.1.10` | renumeración |
> | 28 | Impuesto sobre la renta por pagar | `2.1.12` | `2.1.03.01` | renumeración |
> | 30 | Inventario de materia prima | `1.1.12.01` | `1.1.11.01` | renumeración |
> | 31 | Inventario de productos en proceso | `1.1.12.02` | `1.1.11.02` | renumeración |
> | 32 | Inventario de productos terminados | `1.1.12.03` | `1.1.11.03` | renumeración |
> | 33 | Inversiones a largo plazo | `1.2.13` | `1.2.12` | renumeración |
> | 34 | Mano de obra directa | `5.4.03` | `5.2.01` | fusión |
> | 36 | Maquinaria y equipo | `1.2.14` | `1.2.13` | renumeración |
> | 39 | Pérdidas extraordinarias | `6.7.01` | `6.10.01` | renumeración |
> | 40 | Porción corriente de la deuda a largo plazo | `2.1.13` | `2.1.12` | renumeración |
> | 42 | Publicidad y mercadeo | `6.2.06` | `6.2.01` | fusión |
> | 46 | Sueldos y comisiones de ventas | `6.2.07` | `6.2.06` | renumeración |
> | 49 | Valores negociables | `1.1.13` | `1.1.12` | renumeración |
>
> Los grupos de extensión también se ajustaron: `1.1.12` Inventarios industriales pasa a
> `1.1.11`, `4.4` se llama Ventas de productos, `5.4` mantiene Costos industriales y `6.7`
> Otros gastos no operativos pasa a `6.10` Pérdidas extraordinarias. Los bonos por pagar
> usan `2.2.04`.
>
> **Revisión posterior.** Tres cuentas del caso pasaron de su nodo mixto a una subcuenta
> específica, cada una en el siguiente código libre de su grupo:
>
> | # | Cuenta del caso | Código anterior | Código vigente |
> |---|---|---|---|
> | 5 | Caja y bancos | `1.1.01` | `1.1.01.03` |
> | 12 | Depreciación acumulada | `1.2.11` | `1.2.11.05` |
> | 34 | Mano de obra directa | `5.2.01` | `5.4.03` |
>
> Sus padres (`1.1.01`, `1.2.11` y `5.2.01`) vuelven a ser agrupadores puros, como en el
> Excel original. Las cuentas generales que quedan (RF-01B) son `2.1.03` y `3.2`.

Los códigos de Altamira no aparecen en el PDF: son una propuesta explícita para implementar, compatible con el catálogo original. Reutilizar códigos existentes únicamente en los casos de equivalencia semántica que figuran aquí; conservar el nombre original en el catálogo y el nombre del caso como alias visible. Crear los grupos siguientes antes de las cuentas. No sobreescribir nombres del Excel.

```csv
codigo,nombre
1.1.12,Inventarios industriales
4.4,Ingresos industriales
5.4,Costos industriales
6.7,Otros gastos no operativos
```

### B.1 Las 50 cuentas, 2025 y datos comparativos

Una fila por cuenta. Debe/Haber 2025 son saldos antes de cierre. 2024 y 2023 son importes de presentación: activos y contracuentas con signo (negativo para contracuentas); pasivos, patrimonio, ingresos, costos y gastos con magnitud positiva; devoluciones y dividendos con magnitud positiva a restar. Convertir a naturaleza contable al guardar; 2024 retenidas ya cerradas, 2025 retenidas iniciales. Dividendos 2024 son dato complementario, no volver a restarlos del patrimonio cerrado. Vacío significa no suministrado/no aplicable (2023 solo balance). Los rubros y etiquetas son datos de configuración, no resultados.

```csv
numero_pdf,codigo,nombre_altamira,debe_2025,haber_2025,importe_2024,importe_2023,rubro,etiqueta
1,1.2.12,Activos intangibles (software y licencias),410000,0,350000,320000,otros_activos,intangibles_brutos
2,1.2.11.05,Amortización acumulada de intangibles,0,194000,-150000,-110000,otros_activos,amortizacion_acumulada
3,6.1.09,Arrendamientos,156000,0,144000,,gasto_operativo,arrendamientos
4,2.2.04,Bonos por pagar,0,800000,800000,800000,pasivo_largo,deuda
5,1.1.10,Caja y bancos,337750,0,437250,310000,activo_corriente,caja
6,3.1.01,Capital común,0,1000000,1000000,1000000,patrimonio,capital_comun
7,3.2,Capital pagado en exceso del valor nominal,0,400000,400000,400000,patrimonio,capital_adicional
8,5.4.01,Costo de materiales,3910000,0,3430000,,costo_ventas,materiales
9,5.4.02,Costos indirectos de fabricación,946000,0,857000,,costo_ventas,costos_indirectos
10,1.1.03,Cuentas por cobrar comerciales,1335000,0,1060000,980000,activo_corriente,cxc
11,2.1.08,Cuentas por pagar a proveedores,0,780000,655000,610000,pasivo_corriente,proveedores
12,1.2.11.06,Depreciación acumulada,0,2662000,-2280000,-1950000,activo_fijo,depreciacion_acumulada
13,4.4.02,Devoluciones y descuentos sobre ventas,229000,0,175000,,contra_ingreso,devoluciones
14,3.4.02,Dividendos decretados,83000,0,183000,,cierre_patrimonio,dividendos_declarados
15,2.1.09,Dividendos por pagar,0,40000,46000,40000,pasivo_corriente,dividendos_por_pagar
16,2.1.10,Documentos por pagar (préstamo bancario a corto plazo),0,520000,350000,300000,pasivo_corriente,deuda
17,1.2.02,Edificios,1800000,0,1800000,1800000,activo_fijo,activo_fijo_bruto
18,1.2.05,Equipo de transporte,600000,0,480000,420000,activo_fijo,activo_fijo_bruto
19,1.1.11,Estimación para cuentas incobrables,0,40000,-32000,-29000,activo_corriente,contra_cxc
20,6.2.05,Fletes y distribución,248000,0,215000,,gasto_operativo,fletes
21,6.1.10,Gasto por amortización de intangibles,44000,0,40000,,gasto_operativo,amortizacion
22,6.1.11,Gasto por depreciación,382000,0,330000,,gasto_operativo,depreciacion
23,2.1.11,Gastos acumulados por pagar,0,214000,198000,185000,pasivo_corriente,acumulados
24,1.1.07,Gastos pagados por anticipado,72000,0,65000,60000,activo_corriente,anticipos
25,6.3.01,Gastos por intereses,214000,0,165000,,gasto_no_operativo,intereses
26,6.1.02,Honorarios profesionales,61000,0,52000,,gasto_operativo,honorarios
27,6.4.04,Impuesto sobre la renta del periodo,69500,0,152750,,isr,isr_gasto
28,2.1.12,Impuesto sobre la renta por pagar,0,88000,110000,95000,pasivo_corriente,isr_por_pagar
29,4.3.04,Ingresos financieros,0,12000,18000,,ingreso_no_operativo,ingreso_financiero
30,1.1.12.01,Inventario de materia prima,540000,0,445000,410000,activo_corriente,inventario
31,1.1.12.02,Inventario de productos en proceso,165000,0,150000,140000,activo_corriente,inventario
32,1.1.12.03,Inventario de productos terminados,735000,0,560000,520000,activo_corriente,inventario
33,1.2.13,Inversiones a largo plazo,250000,0,250000,250000,otros_activos,inversion_largo
34,5.4.03,Mano de obra directa,1415000,0,1286000,,costo_ventas,mano_obra
35,6.1.12,Mantenimiento,104000,0,86000,,gasto_operativo,mantenimiento
36,1.2.14,Maquinaria y equipo,3480000,0,2850000,2600000,activo_fijo,activo_fijo_bruto
37,1.2.03,Mobiliario y equipo de oficina,255000,0,230000,210000,activo_fijo,activo_fijo_bruto
38,6.1.13,Otros gastos generales,57000,0,48000,,gasto_operativo,otros_gastos
39,6.7.01,Pérdidas extraordinarias,38000,0,25000,,gasto_no_operativo,perdidas
40,2.1.13,Porción corriente de la deuda a largo plazo,0,250000,200000,200000,pasivo_corriente,deuda
41,2.2.01,Préstamo bancario a largo plazo,0,1600000,1250000,1400000,pasivo_largo,deuda
42,6.2.06,Publicidad y mercadeo,215000,0,172000,,gasto_operativo,publicidad
43,6.1.14,Seguros,70000,0,64000,,gasto_operativo,seguros
44,6.1.04,Servicios públicos,131000,0,118000,,gasto_operativo,servicios
45,6.1.01,Sueldos administrativos,566000,0,520000,,gasto_operativo,sueldos
46,6.2.07,Sueldos y comisiones de ventas,488000,0,430000,,gasto_operativo,sueldos_ventas
47,1.2.01,Terrenos,650000,0,650000,650000,activo_fijo,activo_fijo_bruto
48,3.4.01.01,Utilidades retenidas,0,1976250,1976250,1701000,patrimonio,retenidas
49,1.1.13,Valores negociables,60000,0,120000,150000,activo_corriente,valores_negociables
50,4.4.01,Ventas brutas,0,9540000,8750000,,ingreso_operativo,ventas_brutas
```

### B.2 Tratamiento de las cuentas y creación de seed

- Crear los códigos de B que no estén en A como cuentas imputables; los grupos de B se insertan antes. Para códigos reutilizados mantener identidad por código y alias del caso; guardar el mapeo por escenario si el tratamiento difiere.
- Las cuentas de estimación, depreciación y amortización acumuladas son acreedoras y reducen sus activos; devoluciones son deudoras y reducen ingresos; dividendos decretados son deudores y reducen retenidas. Las pérdidas acumuladas del catálogo original también requieren naturaleza deudora. No inferir el tratamiento por nombre únicamente.
- Asignar `cashflow_bucket` a partir de las etiquetas: caja = conciliación; valores negociables, inversiones, activos fijos brutos e intangibles brutos = inversión; deuda, capital común, capital adicional y dividendos por pagar/declarados = financiamiento; CxC netas, inventario, anticipos, proveedores, acumulados e ISR por pagar = operación; depreciación/amortización del gasto = ajuste no monetario; acumuladas no generan un segundo flujo; retenidas = cierre sin flujo directo. Las demás nominales integran la utilidad neta.
- Para cuentas originales no usadas en Altamira, definir clasificación por jerarquía y naturaleza, y exigir confirmación de rubro/etiqueta si el grupo no es suficiente para determinar el cálculo. No excluirlas del buscador. Bloquear validación definitiva de una cuenta con saldo y mapeo incompleto.
- Generar archivos seed desde los CSV de este PRD, sin requerir el Excel ni el PDF en ejecución. Guardar importes en Decimal y no usar los subtotales de referencia como entradas.

## 16. Anexo C — Parámetros y productos

```csv
parametro,2024,2025,observacion
tasa_isr,0.25,0.25,fracción
acciones,200000,200000,comunes
valor_nominal,5,5,no es precio de mercado
dias,360,360,año comercial
fraccion_ventas_credito,1,1,todas a crédito
dividendos_declarados,183000,83000,2025 vincular a cuenta 3.4.02
precio_mercado,,,no suministrado
sin_bajas_activos,,true,2025 sin ventas ni bajas de fijos/intangibles
```

```csv
periodo,producto,unidades,precio_unitario
2025,Garrafones de 5 galones,1160000,4.50
2025,Cubetas industriales,480000,9.00
```

## 17. Anexo D — Referencias de industria

Valores porcentuales como fracción interna.

```csv
ratio_key,valor,unidad
margen,0.045,fraccion
roa,0.055,fraccion
roe,0.115,fraccion
rotacion_cxc,8,veces
ppc,45,dias
rotacion_inventario,7,veces
rotacion_fijos,2.4,veces
rotacion_activos,1.25,veces
circulante,1.9,veces
rapida,1.1,veces
deuda_activos,0.50,fraccion
interes_ganado,4.5,veces
cobertura_fijos,3,veces
```

## 18. Anexo E — Fixtures de verificación (no son entradas)

Valores impresos en el PDF para 2024. Si la suma de partidas no coincide con un subtotal impreso, registrar la discrepancia y mostrar el resultado calculado, sin modificar datos fuente ni crear ajustes ficticios.

```csv
concepto,valor_pdf_2024
ventas_netas,8575000
costo_ventas,5573000
utilidad_bruta,3002000
gastos_operativos,2219000
uaii,783000
uai,611000
isr,152750
utilidad_neta,458250
upa,2.29
activos_corrientes,2805250
activos_fijos_netos,3730000
activos_totales,6985250
pasivos_corrientes,1559000
pasivos_totales,3609000
patrimonio,3376250
flujo_operacion,734250
flujo_inversion,-330000
flujo_financiamiento,-277000
cambio_caja,127250
caja_final,437250
fcl,227250
```

### Contrato de implementación y aceptación de la carga

El agente debe crear los archivos de datos, migraciones, servicio init y pruebas automatizadas a partir de estos anexos. El catálogo original debe conservar todas sus filas y sus códigos; el caso debe tener exactamente 50 cuentas en 2025 y los saldos de 2023 y 2024 presentes en B. El selector debe incluir todas las cuentas imputables de A y B, aunque no tengan saldo. La carga se ejecuta en una transacción e informa cantidades, diferencias y errores. No presentar una carga como validada si los datos fuente no concilian; distinguir integridad técnica del seed y conciliación financiera, de modo que el usuario pueda abrir y corregir un escenario sin perder el original.
