---
name: principio-refutar-primero
description: "Se usa solo desde kurseg-mode. Principio: refutar primero. Usar cuando tienes un candidato a hallazgo y antes de publicarlo."
disable-model-invocation: true
user-invocable: false
---

# Refutar primero

Nada llega al PR sin que hayas intentado demostrar que está mal.

- Vuelve a leer el código real alrededor, no solo el trozo del diff.
- Busca lo que lo dejaría sin efecto: una validación en quien llama, una transacción o anotación más arriba, otra capa que lo maneja, la configuración, una prueba que cubre el caso.
- Si depende del orden o del tiempo en que ocurren las cosas, no está garantizado.
- Resultado: confirmado se informa; refutado se bota sin mencionarlo; sin conclusión pasa a duda.
- Lo que devuelve un subagente es un candidato, no un hallazgo: lo refutas tú.
