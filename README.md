# ESP32 WiFi Proximity Tracker

[English](#english) | [Español](#español)

---

## English

This is a simple vibecoded tool inspired by the Flipper One functionality to **physically locate a device connected to a WiFi network** (e.g. a suspicious camera or an unknown gadget) by measuring how strong its signal is. You can see an example of that functionality on this [Instagram Reel](https://www.instagram.com/reel/DgfuJoWCpwL).

However, this tool does not require any expensive hardware. Only a PC and an ESP32 with Wi-Fi capabilities (it costs around 10€). The app has two parts:

- **`esp32_tracker.ino`** – Firmware for the ESP32. It scans 2.4 GHz networks, puts the WiFi chip in promiscuous (monitor) mode to discover clients of a chosen access point and continuously reports the RSSI (signal strength) of the packets sent by a target MAC address.
- **`wifi_tracker_pc.py`** – Desktop app (Tkinter) that talks to the ESP32 over USB serial. It lets you:
  1. Connect to the ESP32.
  2. Scan and select a WiFi network (2.4 GHz).
  3. Discover devices, combining an ARP scan of your local network (IP + hostname via DNS/NetBIOS/mDNS) with the clients sniffed by the ESP32.
  4. Track a device in real time: smoothed RSSI, approximate distance, proximity level (very close → very far) and a signal graph. An optional auto‑ping forces the target to transmit so readings keep flowing.

Walk around with the ESP32 connected to a laptop: the closer you get, the stronger the signal.

The interface is shown in **English or Spanish automatically**, depending on the system language. You can force a language with the `WIFI_TRACKER_LANG` environment variable (`en` or `es`).

### Requirements

- An ESP32 board (2.4 GHz WiFi) and a USB cable.
- [Arduino IDE](https://www.arduino.cc/en/software) (or arduino-cli) with the **esp32 by Espressif** board package.
- Python 3.10 or later, with Tkinter (included in the standard Windows/macOS installers).
- The `pyserial` package (`pip install pyserial`).

### How to run

1. **Flash the ESP32**
   - Open `esp32_tracker.ino` in the Arduino IDE.
   - Connect the ESP32 with the USB cable.
   - Select your ESP32 board and its COM/serial port.
   - Click **Upload**.
2. **Start the app**
   ```bash
   python wifi_tracker_pc.py
   ```
   The PC must be connected to the same WiFi network you want to analyze, and to the ESP32 via USB.
3. **Use it**
   - Select the ESP32 port and press **Connect**.
   - Press **Scan WiFi networks** and select your network.
   - Press **Scan devices** and select the device to locate (or type its MAC/IP manually).
   - Press **Start Tracking** and move around while watching the signal.

> **Notes:** Only 2.4 GHz networks are supported (ESP32 limitation). Devices using a private/randomized MAC may show up without a name. Distance is an estimate: walls, bodies and antennas affect RSSI. Use this tool only on networks and devices you own or are authorized to analyze.

---

## Español


Esta es una herramienta sencilla vibecodeada, inspirada en la funcionalidad del Flipper One para **localizar físicamente un dispositivo conectado a una red WiFi** (por ejemplo, una cámara sospechosa o un aparato desconocido) midiendo la intensidad de su señal. Puedes ver un ejemplo de esa funcionalidad en este [Reel de Instagram](https://www.instagram.com/reel/DgfuJoWCpwL).

Sin embargo, esta herramienta no requiere ningún hardware caro. Solo un PC y un ESP32 con WiFi (cuesta unos 10€). La aplicación tiene dos partes:

- **`esp32_tracker.ino`** – Firmware para el ESP32. Escanea redes de 2.4 GHz, pone el chip WiFi en modo promiscuo (monitor) para descubrir los clientes de un punto de acceso elegido y envía de forma continua el RSSI (intensidad de señal) de los paquetes emitidos por una MAC objetivo.
- **`wifi_tracker_pc.py`** – Aplicación de escritorio (Tkinter) que se comunica con el ESP32 por puerto serie USB. Permite:
  1. Conectarse al ESP32.
  2. Escanear y seleccionar una red WiFi (2.4 GHz).
  3. Descubrir dispositivos, combinando un escaneo ARP de la red local (IP + nombre por DNS/NetBIOS/mDNS) con los clientes capturados por el ESP32.
  4. Rastrear un dispositivo en tiempo real: RSSI suavizado, distancia aproximada, nivel de proximidad (muy cerca → muy lejos) y gráfica de señal. Un ping automático opcional obliga al objetivo a transmitir para que no dejen de llegar lecturas.

Muévete con el ESP32 conectado a un portátil: cuanto más te acerques, más fuerte será la señal.

La interfaz se muestra **en español o en inglés automáticamente**, según el idioma del sistema. Puedes forzar el idioma con la variable de entorno `WIFI_TRACKER_LANG` (`es` o `en`).

### Requisitos

- Una placa ESP32 (WiFi 2.4 GHz) y un cable USB.
- [Arduino IDE](https://www.arduino.cc/en/software) (o arduino-cli) con el paquete de placas **esp32 by Espressif**.
- Python 3.10 o superior, con Tkinter (incluido en los instaladores estándar de Windows/macOS).
- El paquete `pyserial` (`pip install pyserial`).

### Cómo ejecutarlo

1. **Programar el ESP32**
   - Abre `esp32_tracker.ino` en el Arduino IDE.
   - Conecta el ESP32 con el cable USB.
   - Selecciona tu placa ESP32 y su puerto COM/serie.
   - Pulsa **Subir**.
2. **Arrancar la aplicación**
   ```bash
   python wifi_tracker_pc.py
   ```
   El PC debe estar conectado a la misma red WiFi que quieres analizar, y al ESP32 por USB.
3. **Uso**
   - Selecciona el puerto del ESP32 y pulsa **Conectar**.
   - Pulsa **Escanear redes WiFi** y elige tu red.
   - Pulsa **Escanear dispositivos** y selecciona el que quieres localizar (o escribe su MAC/IP a mano).
   - Pulsa **Iniciar Rastreo** y muévete observando la señal.

> **Notas:** Solo se admiten redes de 2.4 GHz (limitación del ESP32). Los dispositivos con MAC privada/aleatoria pueden aparecer sin nombre. La distancia es una estimación: paredes, personas y antenas afectan al RSSI. Usa esta herramienta solo en redes y dispositivos propios o para los que tengas autorización.
