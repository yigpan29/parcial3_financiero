# Registro de decisiones implementadas

Este documento dice **qué quedó implementado** frente a la sección 13 del PRD v3.0. Las 22
decisiones confirmadas se implementaron tal como se confirmaron. Las 20 pendientes se
implementaron siguiendo la **propuesta heredada del PRD**, que sigue siendo una propuesta:
ninguna se cierra por inferencia. Todas son visibles en la interfaz (Herramientas →
Políticas de cálculo aplicadas) y en `GET /api/meta`.

## 1. Decisiones confirmadas, tal como se implementaron

| Nº | Decisión | Dónde está |
|---|---|---|
| 2 | Sugerir el siguiente código hijo a partir de una raíz o grupo, con ingreso manual | `GET /api/accounts/suggest`; Captura → + Agregar cuenta → Crear cuenta nueva |
| 8–10 | Autoguardado por celda, recálculo automático y edición directa de partidas en resultados y balance; subtotales bloqueados | `DataGrid`, `ReportTable`, `PUT /api/periods/{id}/balances` |
| 12–13 | Los descuadres se guardan con alerta; quitar una fila exige confirmación | `compute_validation`, confirmación en Captura |
| 16 y 18 | ISR calculado al 25%, no editable, sin botón de corrección; aviso si difiere de la referencia | `compute_income`, rechazo explícito en la API para cuentas de rubro `isr` |
| 19–20 | Semáforo con umbral del 10% y N/D con motivo ante división entre cero | `_semaforo`, `safe_div` |
| 25–26 | Comentarios automáticos por categoría, por reglas y sin IA; dos decimales | `_comments`, `format.ts`, `export/fmt.py` |
| 32 | Restablecer el caso desde los seeds con confirmación explícita | `POST /api/admin/reset?confirm=RESTABLECER` |
| 34–38 | Sin inicio de sesión, sin módulo de respaldo, exportación a XLSX y PDF, modo oscuro exclusivo | toda la aplicación |
| 39–42 | Carga inicial en Docker, seeds inmutables con cambios persistentes, stack confirmado y operación sin internet | `compose.yaml`, `initdb.py`, sin CDN |
| — | Las 13 fórmulas confirmadas, sin alternativas | `RATIO_DEFS` en `ratios.py` |
| 21 (parcial) | Se calculan variación absoluta y relativa | `analysis.py` |

## 2. Decisiones pendientes: propuesta aplicada

| Nº | Pregunta | Qué hace hoy el sistema |
|---|---|---|
| 1 | ¿Crear grupos padre inexistentes? | **No.** Rechaza la creación indicando que el grupo padre no existe; no deja registros parciales |
| 3 | ¿Pedir clasificación adicional si el código no alcanza? | Código completo y nombre como entrada principal; rubro y flujo propuestos por ubicación, con ajustes opcionales y vista previa. **Si el grupo reparte sus cuentas en varios rubros** (`1.2`, `3.4`, `4.3`, `4.4`, `6.4`), el sistema no adivina: pide elegir el rubro, mostrando primero los que ya usa el grupo, y el flujo se completa según el rubro elegido |
| 4 | ¿Ofrecer seleccionar la cuenta si el código ya existe? | Sí: muestra la cuenta existente y permite agregarla directamente al período |
| 5 | ¿Modificar nombre o código existente? | Protege las cuentas con historial: el nombre del Excel no se cambia, se usa el alias del caso. El código no se modifica |
| 6 | ¿Eliminar sin historial y desactivar con historial? | Sí, exactamente así; una cuenta con subcuentas no se elimina |
| 7 | ¿Selección múltiple del catálogo? | Sí: selección múltiple con casillas y alta por lote; en la balanza, `Shift` + flechas selecciona filas |
| 11 | ¿Pegar rangos desde Excel? | Sí, por posición o mapeando por código; lote atómico |
| 14 | ¿Celda vacía es cero o pendiente? | **Celda vacía = cero**; lo pendiente es la ausencia de la fila en el período. Se distingue en el panel de validación |
| 15 | ¿Importes no negativos en Debe y Haber? | Sí: se rechazan negativos y ambos lados positivos en una balanza; se indica usar la columna correspondiente |
| 17 | ¿ISR cero si hay pérdidas? | Sí, ISR cero sin crédito fiscal, con aviso visible |
| 21 | ¿Variación relativa con base negativa? | N/D con el monto absoluto visible y la leyenda de que la política sigue pendiente |
| 22 | ¿Cuenta ausente equivale a cero? | Solo como ausencia confirmada: se avisa cuáles cuentas existen en un solo período del comparativo |
| 23 | ¿Precio de mercado editable para P/U? | Sí, parámetro del período; sin él, P/U es N/D y nunca se usa el valor nominal |
| 24 | ¿Registrar movimientos complementarios de flujo? | Sí: sección, tipo, importe y nota por cuenta; si existen, sustituyen la inferencia por cambio de saldo |
| 27 | ¿Solo Altamira u otras empresas? | El modelo soporta más escenarios y períodos; el caso Altamira es el escenario base protegido |
| 28 | ¿Agregar años nuevos? | Sí, con tipo de período y copia opcional de cuentas y parámetros |
| 29 | ¿Copiar cuentas del año anterior sin importes? | Sí, casilla al crear el período |
| 30 | ¿Cargar retenidas iniciales del cierre anterior? | Sí, casilla al crear el período; usa el cierre calculado, no un valor escrito a mano |
| 31 | ¿Duplicar escenarios? | Sí, aislados; el caso base no se puede eliminar |
| 33 | ¿Editar referencias de industria? | Sí, por período, con las 13 claves validadas |

## 3. Decisiones de implementación que el PRD dejaba abiertas

- **Tasa de ISR:** fija en 25% para el caso. En el escenario base la interfaz la muestra de
  solo lectura; en escenarios duplicados es editable, para no cerrar la extensión a otras
  empresas (pendiente 27). El importe del ISR nunca es editable.
- **Catálogo compartido entre escenarios:** las cuentas son globales y los saldos son por
  período, como indica el modelo de datos del PRD. Duplicar un escenario copia períodos,
  saldos, productos, referencias y movimientos, no el catálogo.
- **Mapeo incompleto:** las cuentas del Excel original que el caso no usa reciben un rubro
  por jerarquía pero quedan marcadas como *mapeo pendiente*. Si una de ellas recibe un
  saldo, el panel de validación lo marca como error y el período no puede validarse hasta
  confirmar su rubro y etiquetas.
- **FCL:** `flujo de operación − compras de activos fijos − dividendos pagados`, donde las
  compras son el aumento de los activos fijos brutos (no incluye intangibles), que es la
  definición que reproduce el 227,250 de 2024 del enunciado.
- **Deuda en el financiamiento:** la deuda de largo plazo y su porción corriente se suman
  en conjunto, de modo que una reclasificación no aparece como nuevo préstamo y pago
  simultáneos.
- **Dividendos pagados:** `declarados + por pagar iniciales − por pagar finales`, y la
  cuenta de dividendos por pagar no vuelve a contarse en el resto del financiamiento.
- **Coherencia de las acumuladas:** si la variación de la depreciación o amortización
  acumulada no coincide con el gasto del período, el sistema avisa de posibles bajas de
  activos sin registrar en lugar de forzar el cuadre.

## 4. Recodificación del catálogo (mapeo v3)

- **Fuente de los códigos.** `backend/seed/mapeo_catalogo_actualizado_v3.json` es la
  referencia del catálogo: códigos, nombres, naturaleza, rubro, tratamiento de flujo y
  etiquetas. Los seeds se regeneran con `backend/seed/apply_mapeo_v3.py` y no se editan a
  mano. Los códigos del mapeo se respetan exactamente; no se inventan cuentas adicionales.
- **Migración por identidad, no por texto.** Varios códigos anteriores se reutilizan con otro
  significado (`1.1.10`, `1.2.12`, `1.2.13`, `2.1.09`, `2.1.10`, `6.1.09` a `6.1.13` y `6.2.06`), así que un
  reemplazo global corrompería los saldos. `app/recode.py` mueve cada cuenta por su número
  de cuenta del caso, comprobándolo antes de tocar nada, y deja todo en la bitácora.
- **Una sola vez.** La recodificación y la realineación del catálogo quedan registradas en
  `schema_migrations`. Reiniciar Docker no las repite ni sobrescribe las ediciones del
  usuario; para volver al mapeo del seed está el restablecimiento explícito del caso.
- **Conservación de cuentas personalizadas.** La realineación no elimina cuentas por su
  nombre. Conserva sus identificadores, jerarquía, saldos, movimientos, etiquetas e
  historial, incluso al forzar la realineación. El campo `excluded_custom_accounts`
  presente en seeds antiguos se ignora. La migración no recupera datos que una versión
  anterior ya hubiera eliminado; estos requieren un respaldo previo.
- **Nombre principal y nombre del caso.** El nombre del Excel original es el principal; el
  de Altamira se muestra debajo, en tipografía secundaria, solo cuando es distinto. Ambos
  son la misma cuenta y los dos sirven para buscar. Donde el mapeo traía el nombre de
  Altamira como nombre principal (`6.2.01`), se conserva el del Excel y el del caso pasa a
  la segunda línea, que es la regla general.
- **Cuentas generales (nodos mixtos).** Una cuenta con subcuentas puede recibir saldo
  directo. El criterio para aceptar un saldo pasó de «no es un grupo» a «no es un
  agrupador puro», y el criterio para colgar una subcuenta pasó de «el padre es un grupo» a
  «el padre admite subcuentas». Convertir una cuenta específica en general es explícito y
  conserva su saldo directo: no se crean subcuentas innecesarias para poder capturar.
- **Doble contabilización.** Cada cuenta general declara si su saldo propio incluye o no a
  las subcuentas. Si las incluye, las subcuentas se excluyen de la agregación; si no se
  puede determinar, se avisa y se pide aclaración. En ningún caso se elimina ni se modifica
  un importe en silencio. Las cuentas generales del catálogo declaran alcance `propio`.
- **Movimientos y cambios de representación.** En inversión y financiamiento, una
  declaración sustituye la variación inferida de toda su familia cuando un saldo
  general `incluye_subcuentas` está presente en cualquiera de los dos períodos. Así,
  pasar de general a detalle o al revés no crea cobros ni pagos artificiales. La
  declaración sin efectivo también sustituye la inferencia, pero aporta cero al flujo
  y a las compras monetarias de activos fijos. Las familias con alcance `propio` se
  calculan por separado.
- **Cada movimiento registrado es un evento.** El alcance del saldo no prueba que dos
  movimientos sean el mismo, aunque coincidan importe, tipo y nota. Se conservan y
  cuentan todos los eventos; si hay declaraciones tanto en la general como en su
  detalle se muestra `movimientos_general_y_detalle` para revisar posibles
  solapamientos. No se elimina ni se modifica ningún registro. Los movimientos de
  operación siguen siendo complementarios al cálculo indirecto.
- **Rubro y tratamiento de flujo.** La matriz pública `CASHFLOWS_BY_BUCKET` es la fuente
  de validación y metadatos. Los ingresos integran la utilidad neta; costos y gastos
  permiten utilidad neta o ajuste no monetario. Un gasto no se puede clasificar como
  capital de trabajo, pues volvería a sumarse a su propio efecto en la utilidad. Los
  192 mapeos del catálogo inicial conservan su validez.
- **Cuentas del caso en subcuenta específica (revisión posterior).** Caja y bancos,
  depreciación acumulada y mano de obra directa pasaron del nodo mixto a una subcuenta:
  `1.1.01` → `1.1.01.03`, `1.2.11` → `1.2.11.05` y `5.2.01` → `5.4.03`. Cada destino es el
  siguiente código libre de su grupo, y `5.4.03` es además el código que la cuenta tenía en
  el anexo B. Sus padres vuelven a ser agrupadores puros, que es lo que son en el Excel
  original, y pierden el nombre del caso, que ahora pertenece a la subcuenta. La
  depreciación acumulada (`1.2.11.05`) y la amortización acumulada (`1.2.11.04`) quedan
  como cuentas hermanas con rubros independientes, de modo que ya no hay ninguna cuenta
  general con saldo en el caso y la duplicidad deja de ser posible aquí. El soporte de
  cuentas generales se mantiene y lo usan `2.1.03` y `3.2`.
- **Correcciones desde los seeds.** Los seeds contienen directamente la numeración final,
  la reserva legal confirmada y la exclusión expresa de la cuenta adicional solicitada.
  Las doce cuentas que estaban pendientes ya tienen rubro y flujo confirmados por el
  usuario, sin revisión pendiente. Los gastos financieros usan el rubro no operativo del
  motor; su flujo integra la utilidad neta.
  Los únicos SQL son los dos archivos de estructura. Las bases existentes se alinean
  mediante `app/recode.py`: identifica las cuentas del caso y los grupos, conserva sus
  ids y saldos, y registra los cambios en auditoría. La actualización se aplica una sola
  vez por versión; los reinicios posteriores conservan las ediciones del usuario.
- **Orden del catálogo.** Numérico y jerárquico por segmento, en el backend y en la
  interfaz. El orden alfabético del texto colocaba `6.10` entre `6.1` y `6.2`.
- **Códigos liberados.** `2.1.11`, `2.1.12`, `1.1.13`, `6.1.14` y `6.10` quedaron libres.
  La sugerencia automática sigue proponiendo el siguiente código del grupo y nunca los
  reutiliza sola; se ofrecen aparte, porque pertenecieron a otra cuenta.
- **Vocabulario de flujo de efectivo.** El mapeo usa `conciliacion` y `sin_flujo_directo`;
  el motor conserva su vocabulario (`conciliacion_caja`, `sin_flujo`, `cierre_sin_flujo`) y
  el generador traduce. Ninguna fórmula cambió.
- **Resultados financieros.** La recodificación no modifica ningún resultado del caso. Se
  comparó la salida completa de los tres períodos antes y después, en los seeds y en la
  base de datos en uso: estado de resultados, balance, conciliación de retenidas, flujo de
  efectivo, FCL, las 13 razones, Du Pont, análisis horizontal y vertical, indicadores
  complementarios y validación del ISR coinciden exactamente. La única diferencia es el
  nuevo chequeo `duplicidad` del panel de validación.
