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
| 3 | ¿Pedir clasificación adicional si el código no alcanza? | Sí, solo lo indispensable: rubro, tratamiento de flujo y etiquetas, con vista previa de lo deducido |
| 4 | ¿Ofrecer seleccionar la cuenta si el código ya existe? | Sí: el error nombra la cuenta existente e invita a seleccionarla en el buscador |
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
