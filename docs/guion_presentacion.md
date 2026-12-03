# Guion de Exposición: Gunbound Numérico

**Duración objetivo:** 9 minutos y 35 segundos, más preguntas<br>
**Expositor 1:** Auccacusi Conde Brayan Carlos, diapositivas 1–7<br>
**Expositor 2:** Layme Salas Rodrigo Fabricio, diapositivas 8–14

El texto entre corchetes es una indicación para los expositores, no se lee en voz alta. Las cifras se presentan tal como aparecen en las diapositivas.

## Expositor 1

### Diapositiva 1: Portada | 0:00–0:25

Buenos días. Somos Brayan Auccacusi y Rodrigo Layme, y presentamos **Gunbound Numérico**, un motor físico bidimensional para un juego de artillería. El proyecto aplica métodos numéricos para representar el terreno, calcular trayectorias y detectar impactos. Nos enfocamos en implementar esos métodos y mostrar cómo trabajan juntos en una aplicación interactiva.

### Diapositiva 2: El problema | 0:25–1:10

Un juego de artillería parece sencillo, pero aparecen tres problemas numéricos. Primero, un terreno formado por segmentos tiene cambios bruscos de pendiente y produce rebotes poco realistas. Segundo, al incorporar viento y arrastre cuadrático, la trayectoria ya no tiene una solución analítica sencilla. Tercero, revisar colisiones solo en instantes discretos puede hacer que el proyectil atraviese el terreno; esto se conoce como *tunneling*. Nuestro reto fue resolver estos problemas sin depender de un motor físico externo ni de una caja negra numérica.

### Diapositiva 3: Arquitectura y pipeline | 1:10–1:55

La solución conecta tres etapas. A partir de puntos de control construimos el terreno con un spline cúbico; el sistema tridiagonal del spline se resuelve con el algoritmo de Thomas en tiempo lineal. Después integramos el movimiento del proyectil con RK4. Finalmente, buscamos el instante de impacto resolviendo una ecuación de raíz. El código mantiene separados los algoritmos numéricos, el modelo físico y la interfaz, lo que facilita probar cada parte.

### Diapositiva 4: Terreno continuo | 1:55–2:30

Aquí comparamos el terreno fragmentado con el terreno interpolado. El spline cúbico natural hace que la altura, la pendiente y la curvatura se conecten suavemente; decimos que la superficie es de clase $C^2$. Esta continuidad importa físicamente: la pendiente determina la normal de la superficie y, por tanto, la dirección del rebote. Además, localizar el intervalo para evaluar el spline se hace mediante búsqueda binaria.

### Diapositiva 5: Cráteres dinámicos | 2:30–3:05

El terreno también puede deformarse después de una explosión. Modificamos los nodos cercanos al impacto para formar un cráter y reconstruimos el spline. El cálculo es lineal en el número de nodos, por lo que la actualización resulta adecuada para el juego. La superficie mantiene continuidad y la normal se vuelve a calcular con su nueva pendiente, de modo que un proyectil posterior rebota sobre el terreno deformado.

### Diapositiva 6: Modelo físico | 3:05–3:50

Este diagrama muestra las fuerzas del modelo: gravedad, viento horizontal y arrastre aerodinámico cuadrático. El estado contiene posición y velocidad en ambos ejes, y esas cuatro variables forman un sistema de ecuaciones diferenciales acopladas. El arrastre depende de la rapidez relativa respecto al viento, así que las ecuaciones no se pueden resolver aquí con una fórmula cerrada simple. Por eso calculamos su evolución numéricamente.

### Diapositiva 7: Comparación de integradores | 3:50–4:35

Comparamos Euler, Velocity-Verlet y Runge-Kutta de cuarto orden frente a una solución de referencia. Con el paso mostrado, Euler tiene un error de aproximadamente 2.1 metros; Verlet, cerca de 0.043 metros; y RK4, alrededor de $7.76$ por $10^{-6}$ metros. Las pendientes de las gráficas confirman los órdenes esperados: uno, dos y cuatro. Esto muestra por qué el integrador elegido afecta directamente la precisión de un disparo.

**Transición:** Hasta aquí hemos presentado el modelo y los métodos de integración. Rodrigo explicará cómo encontramos el impacto, cómo validamos el sistema y cómo esas piezas aparecen en el juego.

## Expositor 2

### Diapositiva 8: Detección exacta de colisiones | 4:35–5:15

Para detectar el contacto definimos la distancia vertical entre el proyectil y el terreno como $g(\tau)=y(\tau)-S(x(\tau))$. Si esa función pasa de positiva a negativa dentro de un paso, sabemos que hubo impacto, pero no basta con quedarse con el extremo del paso. El motor localiza la raíz dentro del intervalo, detiene el proyectil en el punto de contacto y usa la pendiente local para calcular la normal y el rebote.

### Diapositiva 9: Métodos de raíces | 5:15–5:55

Comparamos tres métodos para encontrar esa raíz. Bisección es robusta y garantiza convergencia, aunque necesita 34 iteraciones para la tolerancia indicada. Newton seguro y Secante llegan en cuatro iteraciones en este caso. Newton aprovecha la derivada y se protege con bisección si el paso no es seguro; Secante evita calcular la derivada. Así combinamos rapidez con una alternativa fiable.

### Diapositiva 10: Puntería de la IA | 5:55–6:35

La misma idea de búsqueda de raíces se usa para la CPU rival. Para una potencia de disparo dada calculamos dónde impactaría el proyectil y definimos el error horizontal respecto al objetivo. La bisección ajusta la potencia hasta reducir ese error. Es un ejemplo de cómo una herramienta numérica del motor también resuelve una tarea de juego, no solo una ecuación académica.

### Diapositiva 11: Aseguramiento de calidad | 6:35–7:15

Validamos el proyecto con 25 pruebas automatizadas, todas aprobadas en la ejecución reportada. Las pruebas cubren la interpolación y continuidad del spline, la conservación de energía en el caso sin arrastre, la detección de impactos, la deformación del terreno y la IA. También comprobamos entradas inválidas y casos límite, como nodos repetidos o una derivada nula en Newton. El objetivo es que un resultado correcto no dependa de una sola demostración visual.

### Diapositiva 12: Modos de la aplicación | 7:15–8:00

La aplicación tiene dos modos. El modo Juego permite enfrentarse a la CPU o jugar localmente, y muestra el estado de la partida. El modo Laboratorio permite modificar parámetros físicos y comparar trayectorias. En ambos se pueden exportar datos: el CSV guarda la trayectoria y la captura PNG conserva una imagen del estado. Así, la aplicación también sirve para observar y analizar los resultados.

### Diapositiva 13: Integración del motor | 8:00–8:50

Esta diapositiva reúne el resultado central: no son tres métodos aislados, sino un motor integrado. RK4 calcula la dinámica, el spline representa el terreno y la detección continua localiza el impacto; después, la deformación actualiza la superficie para el siguiente turno. Esa interacción permite disparar sobre un terreno cambiante y obtener colisiones y rebotes consistentes durante la simulación.

### Diapositiva 14: Conclusiones y trabajo futuro | 8:50–9:35

Concluimos que es posible construir una simulación interactiva combinando métodos numéricos implementados desde cero: interpolación suave, integración de alto orden y búsqueda segura de raíces. Como siguientes pasos proponemos un integrador adaptativo RKF45, geometrías cerradas para representar cavernas y un modelo de viento que varíe con la altura. Muchas gracias. Quedamos atentos a sus preguntas.

## Preguntas posibles

**¿Por qué usar RK4 en lugar de Euler?**<br>
En las pruebas comparativas RK4 alcanza el orden cuatro y presenta mucho menos error con el mismo paso. Euler sigue disponible como referencia sencilla para observar la diferencia.

**¿Por qué usar bisección si Newton es más rápido?**<br>
Bisección converge cuando existe un intervalo con cambio de signo. Newton es más veloz cerca de la raíz, pero puede fallar si la derivada es pequeña o el paso sale del intervalo; por eso implementamos una versión segura con respaldo.

**¿Qué significa continuidad $C^2$ en el terreno?**<br>
Que la altura, la primera derivada y la segunda derivada son continuas entre tramos. Esto evita esquinas artificiales y permite obtener una normal estable para los rebotes.

**¿Cómo evitaron las cajas negras?**<br>
Implementamos los algoritmos del núcleo en Python dentro de `src/numerics/`; las pruebas automatizadas verifican sus propiedades y resultados.
