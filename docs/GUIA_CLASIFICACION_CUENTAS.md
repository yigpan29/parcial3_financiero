# Guia detallada de clasificacion de cuentas

La comprobacion adicional con PostgreSQL real y Chromium esta documentada en [VERIFICACION_POSTGRES_NAVEGADOR.md](VERIFICACION_POSTGRES_NAVEGADOR.md).

Esta guia describe la implementacion actual y el catalogo corregido v2.0 aplicado a los seeds. Explica como se asigna un codigo, que se propone automaticamente, que se valida y que necesita revision del usuario. Los anexos muestran las 192 cuentas y las restricciones de sus etiquetas.

Para las pruebas concretas consulte [CASOS_PRUEBA_CLASIFICACION_CUENTAS.md](CASOS_PRUEBA_CLASIFICACION_CUENTAS.md). Para comprobar su ejecucion consulte [RESULTADOS_CASOS_CLASIFICACION.md](RESULTADOS_CASOS_CLASIFICACION.md). Las reglas resumidas estan en [ASIGNACION_CUENTAS_ROBUSTA.md](ASIGNACION_CUENTAS_ROBUSTA.md).

La clasificacion se obtiene del codigo, del catalogo y de las opciones elegidas. **El sistema no interpreta el significado del nombre.** Una ficha tecnicamente coherente puede estar mal ubicada si el usuario eligio un concepto incorrecto.

## 1. Cuenta, saldo y movimiento

Una cuenta identifica un concepto: dinero en un banco, inventario, deuda, ventas o gasto. Su ficha contiene codigo, nombre, naturaleza, rubro, tratamiento de flujo y etiquetas.

| Concepto | Que representa | Ejemplo |
|---|---|---|
| Cuenta | El concepto que se clasifica | Inventario de equipos |
| Saldo | Cuanto corresponde a ese concepto al cierre | Inventario de 1,500 |
| Variacion | Diferencia entre dos saldos | Pasar de 1,000 a 1,500: aumento de 500 |
| Movimiento | Un hecho ocurrido durante el periodo | Compra de 600, pagada o pendiente de pago |
| Periodo | El ejercicio analizado | 2025 |

Crear una cuenta no registra por si mismo una compra, un cobro ni una utilidad. Agregarla al periodo crea una fila sin saldo inicial; despues se capturan los importes. Un saldo final tampoco explica por si solo todos los movimientos del ejercicio.

## 2. Las seis familias y los reportes

| Raiz | Familia | Rubros que puede usar | Reporte principal |
|---|---|---|---|
| 1 | Activos | Activos circulantes, activos fijos, otros activos | Balance |
| 2 | Pasivos | Pasivos circulantes, pasivos a largo plazo | Balance |
| 3 | Patrimonio | Capital contable, movimientos de cierre del patrimonio | Balance y cierre |
| 4 | Ingresos | Ingresos operativos, devoluciones y descuentos, ingresos no operativos | Resultados |
| 5 | Costos | Costo de ventas | Resultados |
| 6 | Gastos | Gastos de operacion, gastos y perdidas no operativos, ISR | Resultados |

Una cuenta no elige exclusivamente entre Balance y Flujo. Inventario aparece con su saldo en Balance y su variacion participa en Operacion. Ventas participa en Resultados y llega al flujo indirecto mediante la utilidad neta.

El rubro decide donde se presenta una cuenta. El tratamiento de flujo decide como se utiliza al explicar el efectivo. Las etiquetas permiten reconocer conceptos que necesitan formulas particulares. Son instrucciones diferentes.

## 3. Como se interpreta el codigo

Ejemplo: `1.1.05.04` identifica una subcuenta dentro del grupo de inventarios.

| Segmento | Significado | Valores para altas nuevas |
|---|---|---|
| 1 | Tipo o familia | 1 a 6 |
| 2 | Grupo dentro de la familia | 1 a 99 |
| 3 | Cuenta principal | 1 a 99 |
| 4 | Subcuenta nueva que recibe saldo | 1 a 99 |

Los dos ultimos segmentos se guardan con dos cifras. `1.01.5.4` y `1.1.05.04` identifican la misma ubicacion despues de normalizarse. No se admite `00` en altas nuevas ni un quinto nivel.

El ultimo numero solo distingue un elemento de sus hermanos. No significa por si mismo Operacion, Inversion, suma o resta.

| Accion | Codigo nuevo permitido | Recibe saldo |
|---|---|---|
| Crear grupo | Dos segmentos, como `1.4` | No |
| Crear cuenta principal agrupadora | Tres segmentos, como `1.4.01` | No |
| Crear cuenta con saldo | Cuatro segmentos, como `1.4.01.01` | Si |
| Seleccionar cuenta historica | Su codigo existente, aunque sea corto | Segun su ficha |

Por ejemplo, `6.1.90`, si esta libre y no reservado, puede ser un nuevo agrupador de tres segmentos, pero no una nueva cuenta con saldo. Para esta ultima se necesita un padre de tres segmentos y un cuarto numero. `6.1.14` esta reservado por su historial y no debe reutilizarse. Las cuentas historicas cortas no se renumeran para poder seleccionarlas.

## 4. Asignacion segura del numero

El formulario permite elegir tipo, grupo y cuenta principal. Muestra nombres y codigos y propone el siguiente numero de subcuenta. Cambiar un segmento superior limpia los inferiores para evitar conservar una rama anterior.

La sugerencia consulta los hijos actuales y las reservas historicas. Propone el siguiente despues del mayor numero ocupado o reservado. No rellena huecos automaticamente. Si llega a 99, ofrece por separado los huecos disponibles que no estan reservados; si no quedan, se elige otra cuenta principal.

Los codigos presentes en migraciones, codigos anteriores y auditoria quedan reservados cuando se liberan. Se rechaza reutilizarlos en otra alta. Los codigos historicos ya ocupados conservan su identidad actual.

Ejemplo: despues de eliminar una cuenta bancaria `.05` sin historial de saldos, su codigo queda reservado y la siguiente sugerencia es `.06`. El codigo del ISR retenido `2.1.04.04`, trasladado a `2.1.03.02`, tampoco se reutiliza para una cuota de la CSS.

Una sugerencia no reserva el numero antes de guardar. Si otra alta lo ocupa primero, el servidor rechaza el duplicado. El codigo no se modifica enviando un campo ignorado en la edicion: una recodificacion necesita su migracion de identidad.

## 5. Como se propone la clasificacion

### 5.1. Padre, antecesores y familia

Para `1.1.05.04`, el padre inmediato es `1.1.05`; los antecesores son `1`, `1.1` y `1.1.05`. La familia considerada incluye las cuentas activas con saldo posible situadas debajo del padre, no los agrupadores puros.

Todos los antecesores deben existir y estar activos. El padre debe admitir subcuentas. Si es una cuenta especifica intermedia, se requiere habilitarlas expresamente; conserva su saldo directo y pasa a general. Una hoja de cuatro segmentos no puede habilitar un quinto nivel.

### 5.2. Orden para el rubro

1. Se busca el rubro del padre o antecesor mas cercano confirmado y sin revision pendiente.
2. Si no existe, se busca un rubro unico en una familia confirmada y sin revision pendiente.
3. Si hay varios rubros sin uno heredado, se exige elegir. Tambien puede exigirse en un grupo personalizado sin informacion concluyente.
4. En los casos restantes se proponen reglas de seccion y raiz. Una propuesta basada solo en una regla general requiere revision cuando la raiz admite varios rubros.

| Seccion | Alternativa programada |
|---|---|
| 1.1 | Activos circulantes |
| 1.2 | Activos fijos |
| 1.3 | Otros activos |
| 2.1 | Pasivos circulantes |
| 2.2 | Pasivos a largo plazo |
| 6.3 y 6.7 | Gastos y perdidas no operativos |

Las alternativas por raiz son Otros activos, Pasivos circulantes, Capital contable, Ingresos operativos, Costo de ventas y Gastos de operacion, respectivamente. **No reemplazan una ambiguedad detectada ni una revision pendiente.**

La raiz 5 solo admite Costo de ventas; puede deducirse incluso en una rama nueva. En una nueva rama de activos se necesita mas informacion para escoger entre sus tres rubros.

### 5.3. Orden para el flujo

La propuesta puede venir de un padre confiable, de una familia con un unico tratamiento confirmado, de etiquetas coherentes o de una alternativa del rubro. Al guardar se validan nuevamente las elecciones.

| Situacion | Comportamiento actual |
|---|---|
| Padre confiable con flujo | Puede proponerlo |
| Familia homogenea confirmada | Puede usar su tratamiento compartido |
| Etiquetas que determinan un unico flujo | Puede deducirlo |
| Familia con varios flujos | Exige elegir o resolver el concepto con etiquetas coherentes |
| Padre pendiente de revision | No inventa el flujo de la hija por un predeterminado |
| Se elige otro rubro con varias opciones | Requiere resolver el flujo |
| Se envia un flujo explicito | Se utiliza solo si cumple las compatibilidades |

Las etiquetas se evalúan como conjunto. **La primera etiqueta seleccionada ya no gana por su orden.** Si identifican conceptos incompatibles, se bloquea la entrada.

Al cambiar rubro, el formulario limpia flujo y etiquetas para revisarlos. Al cambiar etiquetas, conserva un flujo compatible o selecciona la unica opcion disponible; si no existe ninguna, pide corregir la mezcla. Algunas decisiones se completan en el servidor al guardar, siempre con las mismas restricciones.

## 6. Los tratamientos de flujo

Operacion, Inversion y Financiamiento son las tres actividades. Las otras opciones son instrucciones para preparar o comprobar el metodo indirecto.

| Tratamiento | Utilizacion | Ejemplo |
|---|---|---|
| Operacion | Variaciones de activos o pasivos operativos | Inventario, clientes, proveedores |
| Inversion | Movimientos o inferencia por cambios de activos de inversion | Maquinaria, inversiones |
| Financiamiento | Movimientos o cambios de deuda y aportes | Prestamo, capital adicional |
| Conciliacion de efectivo | Efectivo inicial y final para comparar con el flujo | Banco con etiqueta caja |
| Ajuste no monetario | Ajuste a la utilidad por conceptos sin desembolso | Depreciacion, amortizacion |
| Sin flujo propio | No suma por si solo un cobro o pago | Depreciacion acumulada, reserva legal |
| Cierre sin flujo directo | Traslados o resultados acumulados en patrimonio | Utilidades acumuladas |
| Integra la utilidad neta | Ya participa en la utilidad inicial del metodo indirecto | Ventas, costos y gastos ordinarios |

| Rubro | Tratamientos tecnicamente permitidos |
|---|---|
| Activos circulantes | Operacion, Inversion, Conciliacion de efectivo, Sin flujo propio |
| Activos fijos | Inversion, Sin flujo propio |
| Otros activos | Operacion, Inversion, Sin flujo propio |
| Pasivos circulantes o a largo plazo | Operacion, Financiamiento, Sin flujo propio |
| Capital contable | Financiamiento, Cierre sin flujo directo, Sin flujo propio |
| Movimientos de cierre del patrimonio | Cierre sin flujo directo, Sin flujo propio |
| Ingresos operativos, devoluciones e ingresos no operativos | Integra la utilidad neta |
| Costos, gastos e ISR | Integra la utilidad neta, Ajuste no monetario |

Esta matriz no sustituye las etiquetas: un activo circulante puede admitir distintas opciones en general, pero una cuenta identificada como inventario requiere Operacion. Conciliacion de efectivo exige la etiqueta caja. Un gasto no puede tratarse como una variacion de capital de trabajo ni como una entrada de Financiamiento.

## 7. Naturaleza, contracuenta y signos

Activos, costos y gastos son normalmente deudores. Pasivos, patrimonio e ingresos son normalmente acreedores. Una contracuenta tiene naturaleza contraria a la normal de su raiz. Se validan juntos naturaleza y casilla de contracuenta.

Si la propuesta hereda una contracuenta, se exige revisar que el nuevo concepto tambien sea corrector. Las devoluciones y descuentos sobre ventas son contracuentas de ingresos; no basta elegir ese rubro manteniendo una naturaleza incompatible.

El importe presentado depende del rubro y de Debe/Haber:

| Rubros | Importe presentado |
|---|---|
| Activos, costos, gastos, ISR, devoluciones y cierre del patrimonio | Debe menos Haber |
| Pasivos, capital contable e ingresos | Haber menos Debe |

| Ejemplo | Debe | Haber | Presentacion |
|---|---:|---:|---|
| Maquinaria | 10,000 | 0 | +10,000 de activo |
| Depreciacion acumulada | 0 | 2,000 | -2,000 de activo |
| Gasto de electricidad | 100 | 0 | +100 de gasto; la formula de utilidad lo resta |
| Ventas | 0 | 1,000 | +1,000 de ingresos |
| Devoluciones sobre ventas | 100 | 0 | +100 de devoluciones; la formula lo resta a ventas |

Un gasto no es contracuenta solo porque reduce la utilidad. Un aumento de inventario se resta en el flujo por el metodo indirecto, no porque el inventario sea una contracuenta. No existe una casilla que signifique se resta en todos los reportes.

## 8. Etiquetas: significado y restricciones

Las etiquetas permiten reconocer partes de un rubro: caja, inventario y clientes pertenecen a activos circulantes, pero alimentan calculos distintos. Algunas etiquetas describen costos o gastos sin imponer un flujo propio; otras tienen restricciones especificas.

Se proponen las etiquetas de un padre confiable que recibe saldos o la interseccion de una familia confiable. La interseccion contiene solo las marcas presentes en todas las cuentas consideradas. Si una no tiene etiquetas, puede quedar vacia.

| Control | Ejemplo de rechazo |
|---|---|
| Etiqueta incompatible con rubro | inventario en proveedores |
| Etiqueta incompatible con flujo | depreciacion con Integra la utilidad neta |
| Conceptos excluyentes | caja e inventario en la misma cuenta |
| Etiqueta correctora sin contracuenta | depreciacion_acumulada con naturaleza normal de activo |
| Efectivo sin identificacion | Conciliacion de efectivo sin etiqueta caja |
| Etiqueta no reconocida | Una marca que no existe en el contrato del servidor |

`depreciacion_amortizacion` requiere Ajuste no monetario. `dividendos_declarados` usa Sin flujo propio o Cierre sin flujo directo: los dividendos pagados tienen un calculo especifico y no se convierten en una entrada de capital por heredar una etiqueta.

Las restricciones exactas de las 44 etiquetas aparecen en el anexo C. Cambiar un flujo explicitamente no permite saltarse esas restricciones.

## 9. Revision, confirmacion y estado activo

| Campo | Significado |
|---|---|
| Mapeo confirmado | La ficha tiene clasificacion completa y no conserva una revision automatica sin resolver |
| Requiere revision | Hay una condicion o una propuesta que debe comprobarse |
| Activa | Puede seleccionarse en el catalogo habitual |
| Inactiva | Conserva sus relaciones e historial, sin uso habitual en nuevas selecciones |

Una cuenta del catalogo puede tener mapeo confirmado y una condicion pendiente: los seeds conservan 10 casos asi. No significa que un hecho economico haya sido verificado por el programa. Las condiciones se muestran en el anexo D.

Una nueva hija no recibe certeza por pertenecer a un padre pendiente. Se explican los motivos, se conservan las notas disponibles y se exige resolver el flujo. En el formulario se pide revisar rubro, flujo, naturaleza y etiquetas. Una llamada directa sin revision expresa puede crear la cuenta pendiente, con mapeo sin confirmar, cuando los demas campos son validos.

La revision expresa no elude reglas incompatibles. Revisar un gasto no autoriza colocarlo en Financiamiento. La marca tampoco demuestra que se haya interpretado el nombre o que se hayan registrado todos los movimientos necesarios.

## 10. Grupo, general, especifica y alcance del saldo

| Tipo | Recibe saldo | Admite hijos | Uso |
|---|---|---|---|
| Grupo agrupador | No | Si | Organiza niveles |
| Cuenta general | Si | Si | Puede tener saldo propio y detalle |
| Cuenta especifica | Si | No | Registra su propio saldo |

El catalogo conserva cuentas historicas generales y especificas cortas. Una cuenta intermedia puede habilitar subcuentas expresamente y conservar sus importes. Las cuentas nuevas de cuatro segmentos son hojas: no se ofrece una casilla para crearles un quinto nivel.

El alcance aclara si el saldo de una general incluye a sus hijos:

| Alcance | Padre 1,000 e hija 200 | Interpretacion |
|---|---:|---|
| propio | 1,200 | Son importes adicionales |
| incluye_subcuentas | 1,000 | El detalle ya forma parte del padre |
| indeterminado | Requiere aclaracion | Se avisa de posible duplicacion |

La exclusión del detalle incluido se aplica tambien al flujo. Si el padre pasa de 1,000 a 1,200 y su hija de 200 a 400, con alcance incluye_subcuentas el aumento conjunto es **200**, no 400. Es el caso F20. Con alcance propio, ambos cambios son adicionales y suman 400, como en F21.

Los movimientos declarados son eventos; no se eliminan solo porque tengan igual importe o esten en padre e hija. Si describen el mismo evento, deben revisarse. El alcance del saldo no es una orden de borrar movimientos.

## 11. Como llegan las instrucciones a las formulas

### Estado de resultados

| Resultado | Relacion |
|---|---|
| Ventas netas | Ingresos operativos menos devoluciones |
| Utilidad bruta | Ventas netas menos costo de ventas |
| Utilidad operativa | Utilidad bruta menos gastos operativos |
| UAI | Utilidad operativa mas ingresos no operativos menos intereses y otros gastos no operativos |
| ISR | Tasa configurada por UAI positiva; con base no positiva, cero |
| Utilidad neta | UAI menos ISR calculado |

El caso usa 25 % de ISR como configuracion academica. La cuenta capturada de ISR se compara como referencia; los resultados utilizan el impuesto calculado. Esto no es una regla tributaria universal.

### Balance y cierre

Activos totales se comparan con Pasivos mas Patrimonio. Los importes correctores del activo ya tienen signo negativo de presentacion. En una balanza antes del cierre se calcula el cierre correspondiente; en estados cerrados no se repite. La utilidad repercute en patrimonio, sin convertir individualmente todas las cuentas de gastos en cuentas de Balance.

### Flujo indirecto

El flujo comienza con utilidad neta, agrega ajustes no monetarios y considera variaciones operativas y movimientos de Inversion y Financiamiento. Un activo operativo que aumenta se resta; un pasivo operativo que aumenta se suma. Si disminuyen, ocurre el efecto contrario.

Ejemplo: inventario de 1,000 a 1,500 aporta un ajuste operativo de -500. No demuestra por si solo cuanto se pago: tambien importan proveedores y operaciones sin efectivo.

Maquinaria de 5,000 a 7,000 tampoco prueba que se pagaron 2,000. Los movimientos declarados sustituyen inferencias de saldo en la familia correspondiente y distinguen compras, ventas, pagos y reconocimientos sin efectivo.

Dividendos pagados se calculan con decretados y variacion de dividendos por pagar, o con pagos declarados. La comprobacion final es:

**Efectivo inicial + Operacion + Inversion + Financiamiento = Efectivo final.**

F18 muestra por que se rechaza un gasto con Financiamiento. F19 muestra por que no se permite quitar caja a una cuenta de Conciliacion de efectivo. En las pruebas se fuerza su entrada cruda al motor unicamente para demostrar el efecto que evita el servidor.

## 12. Guardado, cambios simultaneos e historial

El servidor valida antes de escribir. Una conversion del padre y el alta se guardan juntas: si la entrada falla, se revierte la conversion. Los bloqueos de jerarquia coordinan altas y cambios de padres; la restriccion unica evita duplicados concurrentes.

La vista previa tiene un identificador de su contenido. El formulario lo envia al guardar. Si cambia la propuesta durante la edicion, se rechaza el alta y se carga otra propuesta para revisar. Las peticiones directas sin ese identificador se validan contra el estado actual, sin garantizar una vista previa anterior.

La auditoria conserva el codigo, el nombre, la clasificacion resuelta, su origen y si hubo revision expresa. Los campos desconocidos de creacion y edicion se rechazan para evitar que una peticion parezca cambiar algo que el servidor ignoro.

## 13. Catalogo corregido y persistencia

El catalogo corregido v2.0 ya esta traducido a `catalog_original.json` y `catalog_altamira.json`. Conserva 192 cuentas y 50 identidades del caso Altamira. Cambian campos de 36 entradas, incluida la ubicacion de ISR retenido, etiquetas, nombres, un rubro y 10 marcas de revision.

| Correccion | Resultado |
|---|---|
| ISR retenido por pagar | `2.1.03.02`, dentro de retenciones y tributos |
| Intereses por arrendamientos financieros | Nombre corregido en `6.3.03`, etiqueta intereses y condicion de revision |
| Multas y recargos fiscales | `6.4.01`, rubro no operativo |
| Otras perdidas no operativas | Nombre actualizado de `6.7` y `6.7.01` |
| Costos y servicios | Etiquetas completadas para identificar sus conceptos |

La ronda 006 prepara el cambio de codigo conservando identidad e importes. La realineacion 007 actualiza las fichas del seed una vez al ejecutar el inicializador en una base existente. Despues, reiniciar no vuelve a aplicar esa realineacion. La generacion repetida de seeds produce los mismos archivos y conserva importes.

Los archivos de referencia no son una consulta a la base activa. Una instalacion existente recibe la actualizacion cuando se ejecuta su inicializador. La validacion de estas modificaciones se realizo con SQLite temporal y motor; PostgreSQL y navegador requieren su ejecucion aparte.

## 14. Preguntas frecuentes y recorrido recomendado

**¿Es malo que un caso se bloquee?** Si el caso contiene un codigo invalido, una reserva historica o una clasificacion incompatible, el bloqueo es el resultado correcto. Una prueba negativa pasa cuando se rechaza la entrada prevista.

**¿Cada numero tiene su flujo?** El codigo identifica una ubicacion. El catalogo y las reglas proponen el tratamiento; las excepciones necesitan datos y revision.

**¿Puedo crear una cuenta que reciba saldo con tres segmentos?** Las nuevas requieren cuatro. Los tres segmentos nuevos se usan para agrupadores; las cuentas historicas cortas existentes siguen disponibles.

**¿Cambiar el nombre reclasifica la cuenta?** No. El nombre se usa para identificar, mostrar y buscar. Elegir un gasto debajo de inventarios puede seguir siendo un error del usuario aunque la ficha tecnica sea completa.

**¿Una opcion explicita siempre gana?** Solo dentro de las compatibilidades. No permite mezclar inventario con deuda ni enviar un flujo incompatible con la etiqueta elegida.

**¿Mapeo confirmado equivale a revision contable completa?** No. La ficha necesita datos suficientes y coherentes; la pertinencia economica y los movimientos reales requieren criterio del usuario.

El recorrido es: elegir una ubicacion adecuada, revisar la propuesta, resolver rubro o flujo ambiguos, habilitar al padre cuando corresponda, revisar excepciones, guardar y capturar importes. Una cuenta no se vuelve correcta por tener todos sus campos llenos.


## Anexo A. Codigos sugeridos para padres que admiten hijos

| Padre | Cuenta | Codigo sugerido | Uso del nuevo nivel | Revision necesaria |
| --- | --- | --- | --- | --- |
| 1 | ACTIVOS | 1.4 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 1.1 | Activos Corriente | 1.1.14 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 1.1.01 | Caja y equivalentes de efectivo | 1.1.01.04 | Cuenta con saldo | Revisar propuesta |
| 1.1.02 | Bancos | 1.1.02.05 | Cuenta con saldo | Revisar propuesta |
| 1.1.04 | Cuentas por cobrar | 1.1.04.04 | Cuenta con saldo | Revisar propuesta |
| 1.1.05 | Inventarios y suministros tecnológicos | 1.1.05.04 | Cuenta con saldo | Revisar propuesta |
| 1.1.11 | Inventarios industriales | 1.1.11.04 | Cuenta con saldo | Revisar propuesta |
| 1.2 | Activos no corriente | 1.2.15 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 1.2.04 | Equipos tecnológicos | 1.2.04.03 | Cuenta con saldo | Revisar propuesta |
| 1.2.11 | Depreciación y amortización acumulada | 1.2.11.07 | Cuenta con saldo | Revisar propuesta; confirmar revision; elegir rubro |
| 1.3 | Activo diferido | 1.3.04 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 2 | PASIVOS | 2.3 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 2.1 | Pasivos corrientes | 2.1.14 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 2.1.02 | Cuentas por pagar | 2.1.02.04 | Cuenta con saldo | Revisar propuesta; elegir flujo |
| 2.1.03 | Retenciones y tributos por pagar | 2.1.03.03 | Cuenta con saldo | Revisar propuesta |
| 2.1.04 | Cuotas obrero-patronales por pagar a la CSS | 2.1.04.05 | Cuenta con saldo | Revisar propuesta |
| 2.1.05 | Sueldos y salarios por pagar | 2.1.05.03 | Cuenta con saldo | Revisar propuesta |
| 2.1.06 | Tesoro Nacional - ITBMS por pagar | 2.1.06.02 | Cuenta con saldo | Revisar propuesta |
| 2.1.08 | Documentos por pagar | 2.1.08.02 | Cuenta con saldo | Revisar propuesta |
| 2.2 | Pasivos no corrientes | 2.2.05 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 3 | Capital (Patrimonio) | 3.5 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 3.1 | Capital social | 3.1.06 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 3.1.05 | Resultado del ejercicio | 3.1.05.03 | Cuenta con saldo | Revisar propuesta |
| 3.2 | Aportes adicionales de socios | 3.2.02 | Agrupador sin saldo | Crear grupo sin saldo |
| 3.4 | Resultados acumulados | 3.4.03 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 3.4.01 | Utilidades o pérdidas acumuladas | 3.4.01.03 | Cuenta con saldo | Revisar propuesta |
| 4 | Ingresos | 4.5 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 4.1 | Ingresos por desarrollo y gestión de software | 4.1.08 | Agrupador sin saldo | Crear grupo sin saldo |
| 4.2 | Ingresos por servicios recurrentes de TI | 4.2.05 | Agrupador sin saldo | Crear grupo sin saldo |
| 4.3 | Otros ingresos | 4.3.05 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 4.4 | Ventas de productos | 4.4.03 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 5 | Costos | 5.5 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 5.1 | Costos directos de desarrollo de software | 5.1.08 | Agrupador sin saldo | Crear grupo sin saldo |
| 5.2 | Costos directos de implementación | 5.2.04 | Agrupador sin saldo | Crear grupo sin saldo |
| 5.2.01 | Mano de obra directa de implementación | 5.2.01.03 | Cuenta con saldo | Revisar propuesta |
| 5.3 | Costos indirectos de tecnología | 5.3.11 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 5.4 | Costos industriales | 5.4.04 | Agrupador sin saldo | Crear grupo sin saldo |
| 6 | Gastos | 6.8 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 6.1 | Gastos administrativos | 6.1.15 | Agrupador sin saldo | Crear grupo sin saldo; elegir flujo |
| 6.2 | Gastos de ventas y comercialización | 6.2.08 | Agrupador sin saldo | Crear grupo sin saldo |
| 6.3 | Gastos financieros | 6.3.04 | Agrupador sin saldo | Crear grupo sin saldo |
| 6.4 | Gastos fiscales y legales | 6.4.05 | Agrupador sin saldo | Crear grupo sin saldo; elegir rubro |
| 6.5 | Servicios básicos | 6.5.04 | Agrupador sin saldo | Crear grupo sin saldo |
| 6.6 | Gastos asociados al ITBMS | 6.6.05 | Agrupador sin saldo | Crear grupo sin saldo |
| 6.7 | Otras pérdidas no operativas | 6.7.02 | Agrupador sin saldo | Crear grupo sin saldo |

## Anexo B. Catalogo vigente de 192 cuentas

Fuente: seeds corregidos v2.0. Son 43 agrupadores, 2 generales y 147 especificas; 149 reciben saldo. Las 10 marcas de revision expresan condiciones registradas; no convierten un supuesto en certeza.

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

## Anexo C. Reglas por etiqueta

| Etiqueta | Rubros permitidos | Flujos restringidos |
| --- | --- | --- |
| caja | Activos circulantes | Conciliación de efectivo |
| valores_negociables | Activos circulantes | Inversión |
| cxc | Activos circulantes | Operación |
| contra_cxc | Activos circulantes | Operación |
| inventario | Activos circulantes | Operación |
| anticipos | Activos circulantes; Otros activos | Operación |
| proveedores | Pasivos circulantes; Pasivos a largo plazo | Operación |
| acumulados | Pasivos circulantes; Pasivos a largo plazo | Operación |
| isr_por_pagar | Pasivos circulantes; Pasivos a largo plazo | Operación |
| deuda | Pasivos circulantes; Pasivos a largo plazo | Financiamiento |
| dividendos_por_pagar | Pasivos circulantes; Pasivos a largo plazo | Financiamiento |
| capital_comun | Capital contable | Financiamiento |
| capital_adicional | Capital contable | Financiamiento |
| retenidas | Capital contable | Cierre sin flujo directo; Sin flujo propio |
| resultado_ejercicio | Capital contable | Cierre sin flujo directo; Sin flujo propio |
| reserva_legal | Capital contable | Sin flujo propio |
| dividendos_declarados | Movimientos de cierre del patrimonio | Sin flujo propio; Cierre sin flujo directo |
| activo_fijo_bruto | Activos fijos | Inversión |
| depreciacion_acumulada | Activos fijos | Sin flujo propio |
| intangibles_brutos | Otros activos | Inversión |
| amortizacion_acumulada | Otros activos | Sin flujo propio |
| inversion_largo | Otros activos | Inversión |
| ventas_brutas | Ingresos operativos | Integra la utilidad neta |
| devoluciones | Devoluciones y descuentos | Integra la utilidad neta |
| ingreso_financiero | Ingresos no operativos | Integra la utilidad neta |
| isr_gasto | Impuesto sobre la renta | Integra la utilidad neta |
| intereses | Gastos y pérdidas no operativos | Integra la utilidad neta |
| perdidas | Gastos y pérdidas no operativos | Segun rubro y revision |
| materiales | Costo de ventas | Segun rubro y revision |
| mano_obra | Costo de ventas | Segun rubro y revision |
| costos_indirectos | Costo de ventas | Segun rubro y revision |
| arrendamientos | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| depreciacion | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Ajuste no monetario |
| amortizacion | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Ajuste no monetario |
| depreciacion_amortizacion | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Ajuste no monetario |
| sueldos | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| sueldos_ventas | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| honorarios | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| servicios | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| seguros | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| mantenimiento | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| fletes | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| publicidad | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |
| otros_gastos | Costo de ventas; Gastos de operación; Gastos y pérdidas no operativos | Segun rubro y revision |

## Anexo D. Condiciones pendientes del catalogo

| Codigo | Cuenta | Condicion registrada |
| --- | --- | --- |
