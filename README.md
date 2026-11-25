# Sistema web de análisis financiero — Industrias Plásticas Altamira, S.A.

Aplicación local que captura, clasifica y analiza estados financieros en tablas editables
tipo hoja de cálculo, y resuelve el parcial 3 de Administración Financiera. **Todos los
resultados se calculan a partir de los datos de entrada**: no hay cifras precargadas en el
código, y cualquier saldo puede modificarse durante la sustentación para ver el efecto
inmediato en los siete módulos.

- Frontend: React + TypeScript + Vite (modo oscuro, sin inicio de sesión), Recharts.
- Backend: FastAPI + Python, motor financiero con `Decimal`.
- Base de datos: PostgreSQL con volumen persistente.
- Todo empaquetado localmente: sin CDN, sin claves de API y sin internet una vez instalado.

## 1. Requisitos

- Docker Desktop (o Docker Engine) con Docker Compose v2.
- Nada más: el catálogo de cuentas y los datos del caso vienen en los archivos *seed*.

## 2. Inicio en un solo comando

```bash
cp .env.example .env          # credenciales locales de PostgreSQL y puertos
docker compose up --build -d
```

Al terminar, abra **http://localhost:8080**.

| Servicio | Qué hace | Puerto en el host |
|---|---|---|
| `db` | PostgreSQL 16 con volumen `altamira_db_data` y healthcheck | no se publica |
| `init` | Aplica migraciones y carga los seeds (transaccional e idempotente) | — |
| `api` | FastAPI; espera a que `init` termine con éxito | 8000 (`/api/docs`) |
| `web` | Interfaz y proxy `/api` hacia la API | 8080 |

### Consultar la carga inicial

```bash
docker compose logs init
```

Debe mostrar las migraciones aplicadas, las cuentas creadas y, por período, el número de
cuentas y las sumas de Debe y Haber. La carga falla con un mensaje claro si algún dato no
cumple las validaciones (50 cuentas en 2025, balanza cuadrada en 20,116,250 por lado,
padres existentes, importes no negativos).

### Detener sin perder datos

```bash
docker compose down           # conserva el volumen y las ediciones
docker compose up -d          # vuelve a levantar con los mismos datos
```

Una segunda inicialización no duplica cuentas ni sobrescribe ediciones: el servicio `init`
detecta que el caso ya está cargado e informa `sin_cambios`.

## 3. Restablecer los datos originales de Altamira

En la barra superior, **Restablecer datos originales** pide confirmación explícita y
recarga el caso base desde los seeds inmutables en una sola transacción. No borra el
volumen, conserva las cuentas que usted haya creado y no toca los demás escenarios.
Equivalente por API:

```bash
curl -X POST "http://localhost:8000/api/admin/reset?confirm=RESTABLECER"
```

## 4. Los siete módulos

| Módulo | Qué calcula |
|---|---|
| 1. Captura de datos | Balanza y estados editables por período, validación Debe = Haber o Activos = Pasivos + Capital, parámetros, productos, referencias de industria y movimientos de flujo |
| 2. Estado de resultados | Ventas netas, costo de ventas, utilidad bruta, UAII, UAI, ISR calculado al 25%, utilidad neta y UPA |
| 3. Balance general | Comparativo con contracuentas restadas, patrimonio de cierre y conciliación de utilidades retenidas |
| 4. Flujo de efectivo | Método indirecto, conciliación exacta con Caja y bancos, y FCL |
| 5. Razones financieras | Las 13 razones con industria, diferencia, tendencia, semáforo del 10% y Du Pont |
| 6. Análisis horizontal y vertical | Variación absoluta y relativa por cuenta y subtotal, análisis vertical y dos gráficos |
| 7. Indicadores complementarios | Escudo fiscal, costo después de impuestos, valor en libros y P/U, ventas por producto, utilidad frente a flujo, Du Pont descompuesto y costo de la política de crédito |

Cada módulo exporta a **XLSX** y **PDF** con el período, las fórmulas o los resultados
pertinentes y la alerta de provisionalidad cuando alguna conciliación falla.

## 5. Cómo trabajar en las tablas

- Doble clic o `F2` para editar; `Enter` baja, `Tab` avanza, las flechas navegan.
- Pegue rangos tabulados desde Excel. Si la primera columna es un código de cuenta, el
  pegado se mapea por código; si no, se aplica posicionalmente desde la celda activa.
  **Si una sola fila del lote es inválida, no se guarda ninguna** y se indican fila, campo
  y motivo.
- `Shift` + flechas selecciona varias filas; `Supr` pone en cero la selección.
- Las celdas de entrada y las calculadas se distinguen visualmente y por etiqueta de
  estado; al pulsar `ƒ` en un resultado se muestra su fórmula, su sustitución y las cuentas
  fuente.
- El guardado es automático en cada edición válida, con estados *guardando / guardado /
  error* en la barra superior. Una edición fallida se conserva en la celda para reintentar.
- **+ Agregar cuenta** ofrece buscar en el catálogo completo (incluidas las cuentas del
  Excel original que el caso no usa) o crear una cuenta nueva por código y nombre, con
  detección automática de jerarquía, padre, naturaleza y rubro.

## 6. Estructura del repositorio

```text
compose.yaml              Servicios db, init, api y web
.env.example              Credenciales locales y puertos
backend/
  app/engine/             Motor financiero (sin dependencias de UI ni de base de datos)
  app/api/                Endpoints REST
  app/export/             Reportes XLSX y PDF
  app/initdb.py           Migraciones + recodificación + carga automática (init)
  app/recode.py           Recodificación del catálogo por identidad de cuenta
  app/seedstore.py        Carga idempotente y restablecimiento
  migrations/001_init.sql Esquema versionado
  migrations/002_catalogo_v3.sql  Cuentas generales, revisión y orden numérico
  seed/                   Datos de carga generados de los anexos del PRD
  seed/generate_seed.py   Generador de los seeds a partir del PRD
  seed/mapeo_catalogo_actualizado_v3.json  Codificación de referencia del catálogo
  seed/apply_mapeo_v3.py  Aplica esa codificación sobre los seeds
  seed/migracion_altamira.json     Plan de recodificación que ejecuta app/recode.py
  tests/                  Pytest: motor, exportación e integración API/DB
frontend/src/             Interfaz React (9 pantallas + grid editable)
e2e/                      Playwright: pruebas de extremo a extremo sobre el navegador
docs/                     Manual de usuario, decisiones e informe ejecutivo
```

## 7. Pruebas

### Unitarias e integración (Pytest)

```bash
# Motor financiero y exportación (no requieren base de datos)
docker compose run --rm api python -m pytest tests/test_engine_altamira.py tests/test_exports.py

# Todo, incluida la integración API + PostgreSQL
docker compose run --rm api python -m pytest
```

### Extremo a extremo (Playwright)

Con el entorno levantado, una vez por máquina:

```bash
cd e2e
npm install
npm run install:browser
```

Y después:

```bash
cd e2e && npm test
```

Conducen un navegador real contra `http://localhost:8080` y recorren las nueve pantallas:
edición de celdas con autoguardado, pegado de rangos desde Excel con lote atómico, alta de
cuentas desde el catálogo y creación por código sugerido, edición directa de partidas en
los estados financieros, semáforo y Du Pont, descarga real de los XLSX y PDF de cada
módulo, escenarios aislados y restablecimiento del caso. Las pruebas que escriben datos
trabajan sobre un escenario duplicado que crean y eliminan ellas mismas, así que el caso
base no queda alterado. `npm run report` abre el informe HTML y `npm run test:headed`
muestra el navegador.

| Ejecución | Qué cubre |
|---|---|
| `npm test` | toda la suite E2E en serie |
| `npm test -- captura.spec.ts` | solo el módulo de captura |
| `npm run test:ui` | modo interactivo de Playwright |

Las pruebas de Pytest validan las referencias 2024 del enunciado **contra los cálculos del
motor**:
utilidad neta 458,250 y UPA 2.29; activos totales 6,985,250 y patrimonio 3,376,250; flujo
de operación 734,250, caja final 437,250 y FCL 227,250. Para 2025 comprueban UAI 278,000,
ISR 69,500, utilidad neta 208,500, retenidas 2,101,750, caja final 337,750 con
conciliación cero, escudo fiscal 106,500 y ventas por producto 9,540,000 sin diferencia.

## 8. El catálogo de cuentas

### 8.1 Tres niveles de uso

El caso Altamira presenta muchas de sus cuentas de manera general, sin detallar su
composición, así que **no es obligatorio llegar al último nivel de codificación**. El
catálogo distingue tres tipos de cuenta:

| Tipo | Recibe saldos | Admite subcuentas | Ejemplo |
|---|---|---|---|
| Grupo agrupador | no | sí | `1.1` Activos Corriente, `1.1.01` Caja y equivalentes |
| Cuenta general | sí | sí | `3.2` Aportes adicionales de socios |
| Cuenta específica | sí | no | `1.1.03` Cuentas por cobrar a clientes |

Tener subcuentas **no** invalida una cuenta: `3.2` admite saldo directo y conserva
disponible `3.2.01`. Las cuentas generales del catálogo son `2.1.03` y `3.2`.

El caso Altamira usa los dos niveles. `1.1.03` Cuentas por cobrar a clientes recibe el
saldo general sin desglosarlo, mientras que caja y bancos, la depreciación acumulada y la
mano de obra directa se registran en subcuentas específicas (`1.1.01.03`, `1.2.11.05` y
`5.4.03`), cuyos padres son agrupadores puros.

Cada cuenta general declara el **alcance de su saldo propio**:

- `propio` — el saldo general no incluye el de las subcuentas; ambos se suman una sola vez.
- `incluye_subcuentas` — el saldo general ya contiene a las subcuentas, que quedan fuera
  de la agregación para no contarlas dos veces.
- `indeterminado` — no se puede determinar. El panel de validación avisa y pide aclaración;
  **no se elimina ni se modifica ningún importe en silencio**.

### 8.2 Los dos nombres de una cuenta

La primera línea es el nombre original del Excel y, debajo, en tipografía secundaria, el
nombre que usa Altamira cuando es distinto. Son la misma cuenta contable y nunca generan
registros financieros independientes. El buscador acepta el código, el nombre original y
el nombre de Altamira, y la presentación se aplica en el catálogo, la captura, el balance,
el estado de resultados y las demás tablas de cuentas.

### 8.3 Regenerar los seeds

Los archivos de `backend/seed/` se versionan. La base viene de los anexos A–E del PRD:

```bash
python backend/seed/generate_seed.py PRD_Sistema_Financiero_Altamira_v3.0.md
```

Sobre esa base se aplica la codificación de referencia del catálogo, que es la fuente de
los códigos, los nombres de Altamira y la clasificación financiera:

```bash
python backend/seed/apply_mapeo_v3.py
```

El segundo paso reescribe el catálogo y los saldos de 2023, 2024 y 2025, y genera el plan
de recodificación `migracion_altamira.json`. Respeta exactamente los códigos del mapeo,
ordena las cuentas numérica y jerárquicamente por cada segmento, conserva las 154 cuentas
del Excel original, agrega las 35 nuevas del caso y verifica que las 50 cuentas de Altamira
estén vinculadas antes de escribir. Los seeds no se editan a mano.

### 8.4 Recodificación de una base existente

`app/recode.py` traslada las cuentas del caso a su codificación nueva **por identidad
contable**, nunca por reemplazo global de códigos: `1.1.10`, `1.2.12`, `1.2.13`, `2.1.10`,
`2.1.12` y `6.2.06` se reutilizan con otro significado, así que un reemplazo por texto
corrompería los saldos. Cada operación comprueba el número de cuenta del caso antes de
mover nada:

El plan va en **rondas**. Cada una parte de los códigos vigentes al terminar la anterior,
se aplica una sola vez y queda registrada en `schema_migrations`, así que una base ya
migrada solo ejecuta las que le falten y una base nueva no ejecuta ninguna.

| Ronda | Qué hace |
|---|---|
| `002_recodificacion_altamira` | del anexo B del PRD a la codificación del mapeo v3 |
| `003_cuentas_especificas_altamira` | caja y bancos, depreciación acumulada y mano de obra directa pasan a subcuenta específica |

| Operación | Qué hace | 002 | 003 |
|---|---|---|---|
| `merge` | el código nuevo ya existe: absorbe la identidad y recibe los saldos | 7 | — |
| `rename` | el código anterior queda libre: se renumera la misma fila | 15 | — |
| `split` | el código anterior sobrevive con otro significado: se crea la cuenta nueva | 1 | 3 |
| `drop_group` | grupo de la extensión anterior que el mapeo ya no contempla | 2 | — |

En la ronda 003 el código anterior sobrevive como agrupador puro, que es lo que es en el
catálogo original del Excel:

| # | Cuenta del caso | Antes | Ahora |
|---|---|---|---|
| 5 | Caja y bancos | `1.1.01` | `1.1.01.03` |
| 12 | Depreciación acumulada | `1.2.11` | `1.2.11.05` |
| 34 | Mano de obra directa | `5.2.01` | `5.4.03` |

Los importes no se modifican: solo cambia la cuenta a la que apuntan. Las cuentas creadas
por el usuario (`origin = personalizada`) no se tocan y todo queda en la bitácora de
auditoría. La migración se aplica una sola vez, dentro de la transacción de arranque, y
queda registrada en `schema_migrations`: **reiniciar Docker no la repite, no duplica
registros y no sobrescribe las ediciones del usuario**. Para volver al mapeo original del
catálogo está el restablecimiento explícito del caso (sección 3).

`GET /api/admin/catalog-check` informa el estado del catálogo: códigos duplicados, cuentas
padre, jerarquía, las 50 cuentas del caso, las cuentas generales con su alcance, las que
cambiaron de código y los mapeos que todavía requieren revisión.

## 9. Notas de alcance

- Sin inicio de sesión, sin autenticación y sin módulo de respaldo o importación de
  respaldos; uso local.
- El ISR es siempre calculado (25% sobre la UAI positiva) y no admite edición por interfaz
  ni por API; el ISR de los datos originales se conserva como referencia histórica y, si
  difiere, el sistema lo avisa.
- Las decisiones pendientes del PRD se implementaron según su propuesta heredada y están
  documentadas en [docs/DECISIONES.md](docs/DECISIONES.md); ninguna se cerró por inferencia
  silenciosa.
- La recodificación del catálogo no cambia ningún resultado financiero del caso: el estado
  de resultados, el balance, la conciliación de retenidas, el flujo de efectivo y el FCL,
  las 13 razones, el Du Pont, el análisis horizontal y vertical, los indicadores
  complementarios y la validación del ISR dan exactamente lo mismo antes y después. Lo
  comprueban `tests/test_catalogo_v3.py` y `tests/test_api_catalogo_v3.py`.
- La sugerencia automática propone el siguiente código del grupo. Los huecos de la
  numeración se ofrecen aparte y nunca se reutilizan de forma automática, porque un código
  liberado pudo pertenecer a otra cuenta. La recodificación dejó libres `2.1.08`, `2.1.11`,
  `6.1.09` y `6.7`–`6.9`; `3.1.02`–`3.1.04` ya faltaban en el Excel original. El mapeo no
  los rellena y el sistema tampoco: no se generan cuentas que nadie pidió.
