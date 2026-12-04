# Examen Parcial de Análisis y Diseño de Algoritmos B — Parte 2: Uso de IA (10%)


| Campo Institucional       | Detalle                                                                    |
| :------------------------- | :-------------------------------------------------------------------------- |
| **Institución**           | Instituto Politécnico Nacional (IPN) — Escuela Superior de Cómputo (ESCOM) |
| **Unidad de Aprendizaje** | Análisis y Diseño de Algoritmos                                            |
| **Alumno**                | José Antonio Martínez Castañón                                             |
| **Boleta**                | `2026630182`                                                               |
| **Fecha**                 | 4 de diciembre de 2026                                                     |


**Archivos Entregables en [`Examen/`](./):**

- 🐍 [Implementación Divide y Vencerás + Dataset Exprofeso (`par_mas_cercano.py`)](./par_mas_cercano.py)
- 🧪 [Suite de Pruebas Unitarias Automatizadas (`test_par_mas_cercano.py`)](./test_par_mas_cercano.py)
- 📊 [Experimento Empírico de Complejidad (`experimento_complejidad.py`)](./experimento_complejidad.py)
- 📈 [Generador de Gráficas de Alta Resolución (`generar_graficas.py`)](./generar_graficas.py)
- 🪙 [Verificación Voraz vs. Programación Dinámica (`cambio_monedas_verificacion.py`)](./cambio_monedas_verificacion.py)
- 💬 [Transcripción Íntegra de la Conversación con la IA (`Conversacion_IA.md`)](./Conversacion_IA.md)
- 📄 [Documento PDF Listo para Entrega (`Entrega_Examen_ADA_PrB.pdf`)](./Entrega_Examen_ADA_PrB.pdf)

---

## Ejercicio 1 (60 Puntos) — Par de Puntos Más Cercanos con Divide y Vencerás

---

### Inciso 1.a — Implementación del Algoritmo y Ejecución sobre Dataset Diseñado Exprofeso

> **Enunciado:** *Con ayuda de IA, implementa el algoritmo en el lenguaje de tu elección. Debe correr sobre un dataset de prueba diseñado exprofeso y reportar el par más cercano y su distancia.*

#### 1. Estructura de la Implementación en Python ([`par_mas_cercano.py`](./par_mas_cercano.py))

Se implementó el algoritmo clásico de **Divide y Vencerás** en Python 3 sobre puntos en el plano euclidiano $\mathbb{R}^2$, rastreando en todo momento tanto la **distancia mínima** $\delta$ como el **par exacto de puntos** $(p_a, p_b)$ que la alcanza:

1. **Preordenamiento único:** Antes de iniciar la recursión, la colección de entrada se ordena una sola vez por coordenada $(x, y)$ para obtener $P_x$.
2. **Caso base (**$n \le 3$**):** Se evalúan directamente los $\binom{n}{2} \le 3$ pares posibles en $O(1)$ y se devuelve la sublista ordenada por $(y, x)$.
3. **División y Conquista:** Se divide $P_x$ en dos mitades balanceadas $P_L = P_x[0 \dots \lfloor n/2 \rfloor - 1]$ y $P_R = P_x[\lfloor n/2 \rfloor \dots n-1]$ separadas por la recta vertical $x_{\text{corte}} = \frac{1}{2}\big(P_x[\lfloor n/2 \rfloor - 1].x + P_x[\lfloor n/2 \rfloor].x\big)$, resolviendo recursivamente ambos subproblemas y tomando $\delta = \min(\delta_L, \delta_R)$.
4. **Combinación lineal:** Se fusionan las listas ordenadas por $y$ de ambas mitades mediante `_fusionar_por_y`, se filtra la franja central $S = \{p \in P_y : |p.x - x_{\text{corte}}| < \delta\}$ y, para cada punto $S[i]$, se inspeccionan únicamente los vecinos posteriores $S[j]$ tales que $S[j].y - S[i].y < \delta$ (a lo sumo $7$ candidatos por propiedad de empaquetamiento geométrico).

```python
def _recursivo_par_cercano(px: Sequence[Punto]) -> Tuple[float, ParPuntos, List[Punto]]:
    n = len(px)
    if n <= 3:
        mejor_dist, mejor_par = fuerza_bruta(px)
        py = sorted(px, key=lambda p: (p.y, p.x))
        return mejor_dist, mejor_par, py

    mitad = n // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)

    dist_izq, par_izq, py_izq = _recursivo_par_cercano(px[:mitad])
    dist_der, par_der, py_der = _recursivo_par_cercano(px[mitad:])
    delta, mejor_par = (dist_izq, par_izq) if dist_izq <= dist_der else (dist_der, par_der)

    py = _fusionar_por_y(py_izq, py_der)
    franja = [p for p in py if abs(p.x - x_corte) < delta]

    m = len(franja)
    for i in range(m):
        pi = franja[i]
        for j in range(i + 1, m):
            pj = franja[j]
            if pj.y - pi.y >= delta:
                break
            d = distancia_euclidiana(pi, pj)
            if d < delta:
                delta = d
                mejor_par = (pi, pj)

    return delta, mejor_par, py
```

#### 2. Diseño del Dataset de Prueba Exprofeso ($N = 16$ puntos)

Un dataset aleatorio común suele tener su par más cercano completamente contenido dentro de una sola mitad, lo que permitiría que incluso una implementación con un paso de combinación defectuoso reportara por accidente la respuesta correcta. Por ello, se diseñó exprofeso un conjunto de $N = 16$ **puntos (`P01`–`P16`)** entregados en orden desordenado con las siguientes propiedades verificables:

- \*\* Óptimo local izquierdo aislado:\*\* En $P_L$ ($x \le 9.85$), el par más cercano interno es `P01(1.00, 2.00)` y `P02(1.00, 4.50)` con $\delta_L = 2.500000$.
- \*\* Óptimo local derecho aislado:\*\* En $P_R$ ($x \ge 10.25$), el par más cercano interno es `P14(16.00, 6.00)` y `P15(16.00, 8.00)` con $\delta_R = 2.000000$, fijando $\delta = \min(2.50, 2.00) = 2.000000$ alrededor de $x_{\text{corte}} = 10.05$.
- \*\* Distractores dentro de la franja vertical $[8.05, 12.05]$:\*\* Los puntos `P07(9.65, 1.50)`, `P11(11.20, 3.80)` y `P10(10.40, 10.20)` ingresan a la franja por su coordenada $x$, pero quedan descartados por la poda vertical $\Delta y \ge \delta$.
- \*\* Par óptimo global cruzando la frontera central:\*\* `P08(9.85, 7.10)` $\in P_L$ y `P09(10.25, 7.40)` $\in P_R$ forman un triángulo rectángulo $3\text{-}4\text{-}5$ escalado por $0.1$:
  $$
  d(\text{P08}, \text{P09}) = \sqrt{(10.25 - 9.85)^2 + (7.40 - 7.10)^2} = \sqrt{0.40^2 + 0.30^2} = \sqrt{0.25} = \mathbf{0.500000}
  $$

![Dataset diseñado exprofeso y par más cercano en la franja](./graficas/01_dataset_exprofeso.png)

#### 3. Salida de Ejecución Real y Reporte del Par Más Cercano

Al ejecutar `python3 Examen/par_mas_cercano.py` (y validar los 6 casos de prueba en `test_par_mas_cercano.py`), el programa reporta:

```text
========================================================================
  PAR DE PUNTOS MÁS CERCANOS — DIVIDE Y VENCERÁS O(n log n)
  Dataset de prueba diseñado exprofeso (N = 16 puntos)
========================================================================
Diagnóstico estructural de la partición principal:
  - Recta divisoria central     : x = 10.05
  - Mínimo solo mitad izquierda : d_L = 2.500000 entre P01(1.00, 2.00) y P02(1.00, 4.50)
  - Mínimo solo mitad derecha   : d_R = 2.000000 entre P14(16.00, 6.00) y P15(16.00, 8.00)
  - Cota inicial de franja      : delta = min(d_L, d_R) = 2.000000

Resultado reportado por Divide y Vencerás:
  - Par más cercano encontrado  : P08(9.85, 7.10)  <-->  P09(10.25, 7.40)
  - Diferencias de coordenadas  : dx = 0.4000, dy = 0.3000
  - Distancia euclidiana mínima : 0.500000

Verificación cruzada contra Fuerza Bruta O(n^2):
  - Distancia Fuerza Bruta      : 0.500000 (P09(10.25, 7.40) y P08(9.85, 7.10))
  - Validación de exactitud     : EXITOSA (coincidencia exacta)
========================================================================
```

---

### Inciso 1.b — Explicación Propia del Alumno (Sin Copiar de la IA)

> **Enunciado:** ***Sin copiar la explicación de la IA**, explica con tus palabras por qué una implementación que reordena la franja por* $y$ *en cada nivel da* $O(n \log^2 n)$*, mientras que mantener el orden por* $y$ *a través de la recursión (estilo merge) la baja a* $O(n \log n)$*. Relaciónalo con el término* $f(n)$ *de la recurrencia.*

<!-- INICIO_1B -->

Reordenar la franja por y agrega más complejidad, ya que el algoritmo de ordenamiento es O(n log n) y es innecesario volver a ordenar todo en cada nivel porque ya vienen ordenadas de la recursión; como esto se hace en cada nivel, provoca que f(n) = n log n.

La relación con la recurrencia sería que, a diferencia de en merge, donde f(n) es O(n) lo que reduce la complejidad total a O(n log n) porque simplemente procesa la franja fusionando cada elemento de las listas ya ordenadas, aquí se tienen log n niveles porque se divide en 2 constantemente. Al final, por la ecuación T(n) = 2T(n/2) + f(n) y dado que f(n) = n log n, nos da O(n log^2 n).

<!-- FIN_1B -->

---

### Inciso 1.c — Experimento Empírico de Verificación de Complejidad $O(n \log n)$

> **Enunciado:** *Diseña y ejecuta un pequeño experimento que **verifique empíricamente** la complejidad: mide operaciones o tiempo para tamaños crecientes y argumenta si el crecimiento observado es consistente con* $O(n \log n)$*.*

#### 1. Diseño Experimental ([`experimento_complejidad.py`](./experimento_complejidad.py))

Para eliminar sesgos tanto de constantes ocultas como de ruido del sistema operativo, se midieron simultáneamente **dos magnitudes complementarias** sobre nubes uniformes reproducibles (`semilla = 2026630182 + n`) en una progresión geométrica de 10 tamaños que multiplica $n$ por $512\times$ ($n \in \{250, 500, 1\,000, 2\,000, 4\,000, 8\,000, 16\,000, 32\,000, 64\,000, 128\,000\}$):

1. **Operaciones elementales exactas (**$\text{Ops}(n)$**):** Versión instrumentada determinista que contabiliza todas las comparaciones del Merge Sort inicial por $x$, las operaciones del caso base, las comparaciones de fusión por $y$, el filtrado de la franja y las evaluaciones de distancia dentro de la franja.
2. **Tiempo real de ejecución (**$T(n)$ **en ms):** Mediana sobre corridas repetidas de `par_mas_cercano(puntos)` sin sobrecarga de contadores y con el recolector de basura pausado durante cada medición (`time.perf_counter()`).

#### 2. Resultados Experimentales Obtenidos


| Tamaño $n$ | $n \log_2 n$    | Operaciones $\text{Ops}(n)$ | $\dfrac{\text{Ops}(n)}{n \log_2 n}$ | Tiempo $T(n)$ (ms) | $\dfrac{T(n)}{n \log_2 n}$ ($\mu\text{s}$) | Razón empírica $\dfrac{\text{Ops}(2n)}{\text{Ops}(n)}$ | Razón teórica $2\!\left(1 + \dfrac{1}{\log_2 n}\right)$ |
| ----------: | ---------------: | ---------------------------: | -----------------------------------: | ------------------: | ------------------------------------------: | :------------------------------------------------------: | :-------------------------------------------------------: |
| $250$      | $1\,991.4$      | $5\,986$                    | $3.0059$                            | $0.262$            | $0.13171$                                  | —                                                      | —                                                       |
| $500$      | $4\,482.9$      | $13\,668$                   | $3.0489$                            | $0.573$            | $0.12788$                                  | $2.283$                                                | $2.251$                                                 |
| $1\,000$   | $9\,965.8$      | $30\,504$                   | $3.0609$                            | $1.115$            | $0.11187$                                  | $2.232$                                                | $2.223$                                                 |
| $2\,000$   | $21\,931.6$     | $67\,871$                   | $3.0947$                            | $2.447$            | $0.11157$                                  | $2.225$                                                | $2.201$                                                 |
| $4\,000$   | $47\,863.1$     | $149\,482$                  | $3.1231$                            | $5.344$            | $0.11165$                                  | $2.202$                                                | $2.182$                                                 |
| $8\,000$   | $103\,726.3$    | $325\,042$                  | $3.1337$                            | $11.384$           | $0.10975$                                  | $2.174$                                                | $2.167$                                                 |
| $16\,000$  | $223\,452.5$    | $702\,625$                  | $3.1444$                            | $24.415$           | $0.10926$                                  | $2.162$                                                | $2.154$                                                 |
| $32\,000$  | $478\,905.1$    | $1\,514\,714$               | $3.1629$                            | $52.514$           | $0.10965$                                  | $2.156$                                                | $2.143$                                                 |
| $64\,000$  | $1\,021\,810.2$ | $3\,240\,810$               | $3.1716$                            | $112.313$          | $0.10992$                                  | $2.140$                                                | $2.134$                                                 |
| $128\,000$ | $2\,171\,620.4$ | $6\,911\,633$               | $3.1827$                            | $243.042$          | $0.11192$                                  | $2.133$                                                | $2.125$                                                 |


![Crecimiento empírico de operaciones y tiempo frente a O(n log n)](./graficas/02_crecimiento_ops_y_tiempo.png)

![Verificación empírica mediante cocientes normalizados](./graficas/03_cociente_normalizado.png)

#### 3. Argumentación de Consistencia con $O(n \log n)$

El crecimiento empírico observado es **plenamente consistente con** $\Theta(n \log n)$ (y por tanto con $O(n \log n)$) bajo tres criterios cuantitativos independientes:

1. **Estabilidad del cociente normalizado (**$\text{Costo}(n) / (n \log_2 n) \to c$**):**
   - Al incrementar $n$ en un factor de $512\times$ (de $250$ a $128\,000$), el cociente $\text{Ops}(n)/(n \log_2 n)$ permanece acotado en una banda sumamente estrecha entre $3.01$ **y** $3.18$ (media $3.13$ para $n \ge 1\,000$), mientras que el tiempo normalizado $T(n)/(n \log_2 n)$ se estabiliza alrededor de $0.111\;\mu\text{s}$ desde $n = 1\,000$ hasta $n = 128\,000$.
   - En contraste (panel izquierdo de la segunda figura), dividir entre $n$ crece linealmente con $\log_2 n$ (descartando $O(n)$) y dividir entre $n \log_2^2 n$ cae a la mitad conforme $n$ crece (descartando un crecimiento cuadrático-logarítmico $\Theta(n \log^2 n)$).
2. **Razón de duplicación teórica vs. observada:**
   - Para una función $g(n) = c \cdot n \log_2 n$, al duplicar el tamaño de entrada la razón esperada es:
    $$R\_{\\text{teórica}}(n) = \\frac{c,(2n)\\log\_2(2n)}{c,n\\log\_2 n} = 2\\left(1 + \\frac{1}{\\log\_2 n}\\right)$$
   - Las razones empíricas medidas decrecen monótonamente de $2.283 \to 2.133$, siguiendo milimétricamente la curva teórica $2.251 \to 2.125$ (y muy lejos del factor $4.0$ propio de un algoritmo cuadrático $O(n^2)$).
3. **Ajuste por mínimos cuadrados ordinarios (**$R^2 \approx 1$**):**
   - $\text{Ops}(n) \approx 3.1823\,(n \log_2 n) - 3\,971.0$ alcanza un coeficiente de determinación $R^2 = 0.9999964$.
   - $T(n) \approx 0.000112\,(n \log_2 n) - 0.275\text{ ms}$ alcanza $R^2 = 0.999928$.

---

## Ejercicio 2 (40 Puntos) — Análisis del Error en la Solución de la IA

> **Enunciado:** *Encuentra el error de la IA al momento de generar la siguiente respuesta.*
>
> **Solución de la IA:** *"Para dar cambio con monedas* $\{1, 5, 12, 25\}$*, el algoritmo voraz toma siempre la moneda más grande posible, lo que garantiza el mínimo número de monedas. Para* $C=15$*: toma* $12$*, luego* $1, 1, 1 \to 4$ *monedas, que es óptimo."*

---

### 1. Identificación Puntual de los Errores de la IA

La respuesta generada por la IA contiene **dos errores fundamentales** (uno fáctico en el caso concreto $C = 15$ y otro conceptual sobre la validez del paradigma voraz):

1. **Error en la optimalidad de** $C = 15$ **(contraejemplo directo en su propio ejemplo):**
   - La IA afirma que para $C = 15$ entregar $12 + 1 + 1 + 1$ (**4 monedas**) *"es óptimo"*.
   - **Esto es falso:** utilizando únicamente tres monedas de denominación $5$ (que pertenece al conjunto dado $\{1, 5, 12, 25\}$) se obtiene:
     $$
     5 + 5 + 5 = 15 \quad \Longrightarrow \quad \mathbf{3\text{ monedas}} < 4\text{ monedas}
     $$
   - Por lo tanto, el mínimo real de monedas para $C = 15$ es $3$, no $4$. Irónicamente, el caso $C = 15$ que la IA usó para ilustrar su respuesta es precisamente el **primer contraejemplo positivo** que refuta su afirmación.
2. **Error teórico de generalización (asumir la propiedad de elección voraz en un sistema no canónico):**
   - La IA asegura que *"tomar siempre la moneda más grande posible garantiza el mínimo número de monedas"*. Esa propiedad **solo es verdadera en sistemas monetarios canónicos** (como $\{1, 5, 10, 25\}$).
   - El sistema $D = \{1, 5, 12, 25\}$ **no es canónico**, por lo que **falla la propiedad de elección voraz (*greedy-choice property*)**: al elegir localmente la moneda más grande disponible ($12 \le 15$), el algoritmo voraz compromete irreversiblemente su solución al subproblema residual $C' = 15 - 12 = 3$, el cual solo puede cubrirse con $1 + 1 + 1$ ($3$ monedas adicionales), impidiendo explorar el uso equilibrado de monedas medianas ($5 + 5 + 5$).

---

### 2. Verificación Formal mediante Programación Dinámica ([`cambio_monedas_verificacion.py`](./cambio_monedas_verificacion.py))

Dado que el problema del cambio de monedas sí posee **subestructura óptima** pero no propiedad de elección voraz para sistemas arbitrarios $D$, el método correcto para garantizar el óptimo global es **Programación Dinámica** mediante la relación de recurrencia de Bellman:

$$
dp[0] = 0, \qquad dp[c] = \min_{\substack{d \in D \\ d \le c}} \big(1 + dp[c - d]\big) \quad \text{para } c \ge 1
$$

Evaluando $dp[c]$ desde $c = 1$ hasta $c = 15$ con $D = \{1, 5, 12, 25\}$:

- Para $c = 15$, las transiciones candidatas son:
  - Usando $d = 1$: $1 + dp[14] = 1 + 3 = 4$ monedas ($12 + 1 + 1 + 1$).
  - Usando $d = 5$: $1 + dp[10] = 1 + 2 = \mathbf{3\text{ monedas}}$ ($5 + 5 + 5$).
  - Usando $d = 12$: $1 + dp[3] = 1 + 3 = 4$ monedas ($12 + 1 + 1 + 1$, la elección voraz subóptima).

$$
dp[15] = \min\{4,\; 3,\; 4\} = \mathbf{3\text{ monedas}} \quad (\text{combinación óptima: } \{5, 5, 5\})
$$


| Monto $c$ | Óptimo Real `dp[c]` | Combinación Óptima | Salida Voraz | Combinación Voraz   | ¿Voraz es Óptimo?       |
| :---------: | :-------------------: | :------------------ | :------------: | :------------------- | :-----------------------: |
| $3$       | $3$                 | `[1, 1, 1]`        | $3$          | `[1, 1, 1]`         | Sí                      |
| $5$       | $1$                 | `[5]`              | $1$          | `[5]`               | Sí                      |
| $10$      | $2$                 | `[5, 5]`           | $2$          | `[5, 5]`            | Sí                      |
| $12$      | $1$                 | `[12]`             | $1$          | `[12]`              | Sí                      |
| $14$      | $3$                 | `[12, 1, 1]`       | $3$          | `[12, 1, 1]`        | Sí                      |
| $15$      | $3$                 | **`[5, 5, 5]`**    | $4$          | **`[12, 1, 1, 1]`** | **No (Error de la IA)** |
| $16$      | $4$                 | `[5, 5, 5, 1]`     | $5$          | `[12, 1, 1, 1, 1]`  | No (Contraejemplo)      |
| $20$      | $4$                 | `[5, 5, 5, 5]`     | $5$          | `[12, 5, 1, 1, 1]`  | No (Contraejemplo)      |
