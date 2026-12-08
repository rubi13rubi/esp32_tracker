#include <WiFi.h>
#include "esp_wifi.h"

enum Mode { MODE_IDLE, MODE_SNIFF_STA, MODE_TRACK };
volatile Mode currentMode = MODE_IDLE;

portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;

// Datos para descubrimiento de clientes (SNIFF_STA)
const int MAX_STATIONS = 40;
struct Station {
  uint8_t mac[6];
  int8_t rssi;
};
Station stations[MAX_STATIONS];
int stationCount = 0;
uint8_t targetBssid[6];
unsigned long sniffStartTime = 0;
const unsigned long SNIFF_DURATION_MS = 4000;

// Datos para rastreo continuo (TRACK)
uint8_t targetMac[6];
volatile int32_t rssiSum = 0;
volatile int32_t rssiCount = 0;
unsigned long lastReportTime = 0;

bool parseMac(const String& str, uint8_t out[6]) {
  unsigned int m[6];
  if (sscanf(str.c_str(), "%x:%x:%x:%x:%x:%x",
             &m[0], &m[1], &m[2], &m[3], &m[4], &m[5]) != 6) {
    return false;
  }
  for (int i = 0; i < 6; i++) out[i] = (uint8_t)m[i];
  return true;
}

void formatMac(const uint8_t mac[6], char* buf) {
  sprintf(buf, "%02X:%02X:%02X:%02X:%02X:%02X",
          mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
}

void snifferCallback(void* buf, wifi_promiscuous_pkt_type_t type) {
  if (type != WIFI_PKT_DATA && type != WIFI_PKT_MGMT) return;

  wifi_promiscuous_pkt_t* pkt = (wifi_promiscuous_pkt_t*)buf;
  if (pkt->rx_ctrl.sig_len < 24) return;

  const uint8_t* addr1 = &pkt->payload[4];   // Receptor (RA)
  const uint8_t* addr2 = &pkt->payload[10];  // Transmisor (TA)
  int8_t rssi = pkt->rx_ctrl.rssi;

  if (currentMode == MODE_TRACK) {
    // Filtramos por Addr2 para medir únicamente la señal que SALE del objetivo
    if (memcmp(addr2, targetMac, 6) == 0) {
      portENTER_CRITICAL(&mux);
      rssiSum += rssi;
      rssiCount++;
      portEXIT_CRITICAL(&mux);
    }
  } else if (currentMode == MODE_SNIFF_STA) {
    // Capturamos clientes enviando paquetes al BSSID seleccionado (ignora multicast/broadcast)
    if (memcmp(addr1, targetBssid, 6) == 0 &&
        memcmp(addr2, targetBssid, 6) != 0 &&
        (addr2[0] & 0x01) == 0) {
      portENTER_CRITICAL(&mux);
      bool found = false;
      for (int i = 0; i < stationCount; i++) {
        if (memcmp(stations[i].mac, addr2, 6) == 0) {
          stations[i].rssi = rssi;
          found = true;
          break;
        }
      }
      if (!found && stationCount < MAX_STATIONS) {
        memcpy(stations[stationCount].mac, addr2, 6);
        stations[stationCount].rssi = rssi;
        stationCount++;
      }
      portEXIT_CRITICAL(&mux);
    }
  }
}

void stopPromiscuous() {
  currentMode = MODE_IDLE;
  esp_wifi_set_promiscuous(false);
}

void startPromiscuous(uint8_t channel, Mode mode) {
  stopPromiscuous();
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(50);

  currentMode = mode;
  esp_wifi_set_promiscuous_rx_cb(&snifferCallback);
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_channel(channel, WIFI_SECOND_CHAN_NONE);
}

void handleCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "PING_ESP") {
    Serial.println("PONG");
  }
  else if (cmd == "STOP") {
    stopPromiscuous();
    Serial.println("STOPPED");
  }
  else if (cmd == "SCAN_AP") {
    stopPromiscuous();
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();
    delay(100);

    int n = WiFi.scanNetworks(false, true);
    for (int i = 0; i < n; i++) {
      String ssid = WiFi.SSID(i);
      if (ssid.length() == 0) ssid = "<Red Oculta>";
      ssid.replace("|", "_");
      Serial.printf("AP|%s|%s|%d|%d\n",
                    ssid.c_str(),
                    WiFi.BSSIDstr(i).c_str(),
                    WiFi.channel(i),
                    WiFi.RSSI(i));
    }
    WiFi.scanDelete();
    Serial.println("SCAN_AP_DONE");
  }
  else if (cmd.startsWith("SNIFF_STA|")) {
    int p1 = cmd.indexOf('|');
    int p2 = cmd.indexOf('|', p1 + 1);
    if (p2 == -1) return;

    int ch = cmd.substring(p1 + 1, p2).toInt();
    String bssidStr = cmd.substring(p2 + 1);
    if (ch < 1 || ch > 13 || !parseMac(bssidStr, targetBssid)) {
      Serial.println("ERR|Parametros SNIFF_STA invalidos");
      return;
    }

    portENTER_CRITICAL(&mux);
    stationCount = 0;
    portEXIT_CRITICAL(&mux);

    sniffStartTime = millis();
    startPromiscuous((uint8_t)ch, MODE_SNIFF_STA);
  }
  else if (cmd.startsWith("TRACK|")) {
    int p1 = cmd.indexOf('|');
    int p2 = cmd.indexOf('|', p1 + 1);
    if (p2 == -1) return;

    int ch = cmd.substring(p1 + 1, p2).toInt();
    String macStr = cmd.substring(p2 + 1);
    if (ch < 1 || ch > 13 || !parseMac(macStr, targetMac)) {
      Serial.println("ERR|Parametros TRACK invalidos");
      return;
    }

    portENTER_CRITICAL(&mux);
    rssiSum = 0;
    rssiCount = 0;
    portEXIT_CRITICAL(&mux);

    lastReportTime = millis();
    startPromiscuous((uint8_t)ch, MODE_TRACK);
    Serial.println("TRACK_STARTED");
  }
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(200);
  Serial.println("READY");
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    handleCommand(cmd);
  }

  if (currentMode == MODE_SNIFF_STA && (millis() - sniffStartTime >= SNIFF_DURATION_MS)) {
    stopPromiscuous();
    char macBuf[18];
    for (int i = 0; i < stationCount; i++) {
      formatMac(stations[i].mac, macBuf);
      Serial.printf("STA|%s|%d\n", macBuf, stations[i].rssi);
    }
    Serial.println("SNIFF_STA_DONE");
  }

  if (currentMode == MODE_TRACK && (millis() - lastReportTime >= 150)) {
    lastReportTime = millis();
    int32_t sum = 0;
    int32_t cnt = 0;

    portENTER_CRITICAL(&mux);
    sum = rssiSum;
    cnt = rssiCount;
    rssiSum = 0;
    rssiCount = 0;
    portEXIT_CRITICAL(&mux);

    if (cnt > 0) {
      int avgRssi = sum / cnt;
      Serial.printf("RSSI|%d|%d\n", avgRssi, cnt);
    }
  }
}