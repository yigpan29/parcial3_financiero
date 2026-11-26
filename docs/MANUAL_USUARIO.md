# Manual de usuario (3 páginas)

## Página 1 — Arrancar y orientarse

### Iniciar el sistema

1. Abra una terminal en la carpeta del proyecto.
2. `cp .env.example .env`
3. `docker compose up --build -d`
4. Abra **http://localhost:8080**. No hay inicio de sesión.

Para ver la carga inicial: `docker compose logs init`. Para detener sin perder datos:
`docker compose down`. Al volver a levantar, sus ediciones siguen allí.

### La barra superior

- **Escenario:** el caso base de Altamira o cualquier duplicado suyo.
- **Período:** el año que está analizando (2023, 2024, 2025 o los que agregue).
- **Comparar con:** el período base del comparativo. El flujo de efectivo, las razones, el
  análisis horizontal y los indicadores necesitan un comparativo.
- **Estado de guardado:** *guardando*, *guardado* o *error*. No hay botón Guardar.
- **Duplicar escenario:** crea una copia aislada para experimentar sin tocar el caso base.
- **Restablecer datos originales:** recarga el caso desde los archivos originales; pide
  confirmación y conserva las cuentas que usted haya creado.

### El menú lateral

Inicio, Catálogo de cuentas, Captura de datos y los seis módulos de análisis. Abajo,
Validación, escenarios y auditoría.

### Qué es editable y qué no

- Fondo oscuro con borde al enfocar = **celda de entrada**.
- Fondo plano y gris = **celda calculada**, de solo lectura.
- El botón **ƒ** de cualquier resultado muestra su fórmula, la sustitución con números y
  las cuentas que lo alimentan.
- Los negativos se muestran entre paréntesis y todo se presenta con dos decimales.
- **N/D** significa que el valor no es calculable; el motivo siempre se indica (por
  ejemplo, división entre cero o falta el precio de mercado).

---

## Página 2 — Capturar y modificar datos

### Editar la balanza

En **Captura de datos** está la tabla del período. Doble clic o `F2` entra en edición;
`Enter` guarda y baja; `Tab` avanza; las flechas navegan sin editar. Cada edición válida se
guarda sola y recalcula los siete módulos. Si escribe algo que no es un número, la celda se
marca en rojo, **conserva lo que escribió** para que lo corrija y nada se guarda.

### Pegar desde Excel

Copie un rango en Excel y péguelo sobre la tabla:

- Si la primera columna del rango son códigos de cuenta, cada fila se aplica a su cuenta.
- Si no, el rango se pega desde la celda activa hacia abajo y hacia la derecha.
- **Si una sola fila es inválida, no se guarda ninguna** y se le indica la fila, el campo y
  el motivo.

`Shift` + flechas selecciona varias filas y `Supr` las pone en cero.

### Los dos nombres de una cuenta

En todas las tablas, la primera línea es el **nombre original del catálogo del Excel** y,
debajo, en letra más pequeña y tenue, el **nombre que usa Altamira** cuando es distinto.
Por ejemplo, `1.1.03` se lee «Cuentas por cobrar a clientes» con «Cuentas por cobrar
comerciales» debajo.
Si los dos nombres coinciden, aparece solo uno. Son la misma cuenta contable: no hay dos
registros ni dos saldos. Puede buscar por el código, por el nombre original o por el de
Altamira, y encontrará la misma cuenta.

### Cuentas generales y cuentas específicas

No hace falta llegar al último nivel de codificación. Hay tres tipos de cuenta:

- **Grupo agrupador** — solo organiza el catálogo y no recibe saldos (`1.1`, `2.2`).
- **Cuenta general** — recibe saldo directo **y** conserva sus subcuentas, como `3.2`
  Aportes adicionales de socios. Tener subcuentas no la hace inválida.
- **Cuenta específica** — recibe saldo directo y no tiene subcuentas.

El caso Altamira usa los dos niveles. `1.1.03` Cuentas por cobrar a clientes lleva el saldo
general sin desglosar, mientras que caja y bancos, la depreciación acumulada y la mano de
obra directa están en subcuentas: `1.1.01.03`, `1.2.11.05` y `5.4.03`.

Si captura un importe en una cuenta general **y** en alguna de sus subcuentas, la fila se lo
indica y el panel de validación lo revisa. Cuando el saldo general ya incluye a las
subcuentas, estas no se vuelven a sumar en los reportes. Cuando no se puede determinar, el
sistema **avisa y le pide que lo aclare**: nunca borra ni cambia un importe por su cuenta.
El alcance se indica en *Catálogo de cuentas* → *Editar* → *Alcance del saldo general*.

### Agregar cuentas

**+ Agregar cuenta** ofrece dos caminos:

1. **Seleccionar del catálogo.** Busque por código, nombre original o nombre de Altamira
   entre todas las cuentas que admiten saldo (incluidas las cuentas generales y las del
   Excel original que el caso no usa), marque una o varias y confirme. Las cuentas ya
   agregadas aparecen bloqueadas. Las filas nuevas entran **sin saldo**: usted decide el
   importe.
2. **Crear cuenta nueva.** Escriba el **código completo** (por ejemplo `6.1.14`) y el
   **nombre**. El sistema muestra dónde quedará la cuenta y propone automáticamente
   rubro, naturaleza, flujo y etiquetas a partir de su ubicación. Los ajustes manuales
   están en *Ajustar clasificación (opcional)*. Si el código ya existe, puede agregar esa
   cuenta al período directamente. Al guardar, la cuenta queda disponible para otros
   períodos y escenarios, y se agrega al período actual sin saldo inicial.

   **Cuando el rubro es dudoso.** En los grupos donde las cuentas se reparten en más de un
   rubro (por ejemplo `1.2`, con activos fijos y otros activos; `4.4`, con ventas y
   devoluciones; `6.4`, con gastos e ISR) el código no basta para decidir. El sistema no
   adivina: muestra el aviso *Elige el rubro de esta cuenta* y una lista con los rubros que
   ya usa el grupo primero. Hasta que elija uno no se puede crear la cuenta. El
   tratamiento de flujo se completa según el rubro elegido.

   En *No sé qué código usar* puede pedir el siguiente código del grupo. Si tiene huecos, se los
   muestra aparte como *códigos libres* y usted elige: no se reutilizan solos, porque un
   código liberado pudo pertenecer antes a otra cuenta. Para colgar una subcuenta de una
   cuenta específica hay que convertirla en cuenta general, lo que se le pide de forma
   explícita y conserva su saldo directo.

Quitar una fila pide confirmación y recalcula todo. La cuenta permanece en el catálogo.

### Parámetros, productos, industria y movimientos

Debajo de la balanza puede capturar acciones en circulación, valor nominal, días
comerciales, fracción de ventas a crédito, dividendos declarados y **precio de mercado por
acción** (sin él, la razón precio/utilidad queda en N/D). También las unidades y precios
por producto, las 13 referencias de industria y los movimientos complementarios de flujo
(compras, ventas o bajas) cuando el cambio de saldo no describe el movimiento real.

El impuesto sobre la renta **no se captura**: siempre se calcula al 25% sobre la UAI
positiva. Si el ISR de los datos originales difiere del calculado, el sistema lo avisa y
usa el calculado en todos los módulos.

### Editar desde los estados financieros

En **Estado de resultados** y **Balance general** las partidas individuales son editables y
se guardan en el mismo registro de captura: no se duplican datos. Los subtotales, el ISR, la
UPA y el resto de resultados derivados son de solo lectura.

---

## Página 3 — Leer los resultados y exportar

### Los módulos de análisis

- **Estado de resultados:** de ventas brutas a UPA, con el detalle de cada cuenta.
- **Balance general:** comparativo, con las contracuentas restando dentro de su rubro. En
  una balanza antes del cierre calcula el patrimonio de cierre sin alterar la balanza y
  concilia las utilidades retenidas con el período anterior.
- **Flujo de efectivo:** método indirecto, con el detalle de cada ajuste, la conciliación
  exacta contra Caja y bancos y el flujo de caja libre. Si no cuadra, se dice por qué; no se
  inventan ajustes.
- **Razones financieras:** las 13 razones de ambos años contra la industria, con
  diferencia, tendencia y semáforo (verde si iguala o mejora la referencia, amarillo hasta
  10% de desviación desfavorable, rojo si la supera). Incluye Du Pont y un comentario
  automático por categoría.
- **Análisis horizontal y vertical:** variación absoluta y relativa por cuenta y subtotal,
  análisis vertical sobre ventas netas o activos totales, y dos gráficos con los mismos
  datos de las tablas.
- **Indicadores complementarios:** escudo fiscal, costo después de impuestos, valor en
  libros, UPA, DPA y P/U, ventas por producto, utilidad frente a flujo de operación, Du Pont
  descompuesto y costo de la política de crédito.

### Panel de validación

En Inicio y en Captura aparece el estado de la balanza, el balance, las utilidades
retenidas, la caja, el ISR, las ventas por producto, el mapeo de cuentas, la posible
duplicidad entre una cuenta general y sus subcuentas, los saldos sobre cuentas que solo
agrupan y los saldos contrarios a su naturaleza. Si algo falla, los datos **se guardan
igual** pero los reportes se marcan como **provisionales** y el período no puede marcarse
como validado hasta corregirlo.

### Exportar

Cada módulo tiene **Exportar XLSX** y **Exportar PDF**. El archivo lleva el período, las
fórmulas o los resultados pertinentes, los avisos y, si corresponde, la advertencia de
reporte provisional. En Inicio, *Exportar* genera el reporte completo con los siete módulos.

### Durante la sustentación

1. Vaya a **Captura de datos** y cambie un saldo (por ejemplo, los intereses).
2. Observe el estado *guardado* en la barra superior.
3. Abra **Estado de resultados**: la UAII no cambia, pero sí la UAI, el ISR y la utilidad
   neta.
4. Abra **Razones financieras**: cambian las coberturas y el semáforo.
5. Si quiere experimentar sin riesgo, **duplique el escenario** primero; si algo se
   desordena, **Restablecer datos originales** devuelve el caso tal como estaba.
