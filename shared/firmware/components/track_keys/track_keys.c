#include "track_keys.h"

#include "sdkconfig.h"

#if CONFIG_TRACK_KEYS_ENABLE

#include <stdlib.h>
#include <string.h>
#include "cJSON.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "keys_logic.h"
#include "lwip/sockets.h"
#include "status_led.h"

#define POLL_MS 10
#define RPC_PORT 1705
#define RPC_TIMEOUT_S 3
#define RESP_MAX (32 * 1024)  // Server.GetStatus lists every client the server has ever seen

static const char *TAG = "track_keys";
#if CONFIG_TRACK_KEYS_SINGLE
static const int GPIO[] = {CONFIG_TRACK_KEYS_GPIO_PLAY};
#else
static const int GPIO[KEY_COUNT] = {CONFIG_TRACK_KEYS_GPIO_PREV, CONFIG_TRACK_KEYS_GPIO_PLAY,
                                    CONFIG_TRACK_KEYS_GPIO_NEXT};
#endif
#define GPIO_N (sizeof GPIO / sizeof GPIO[0])
static QueueHandle_t s_queue;
static portMUX_TYPE s_lock = portMUX_INITIALIZER_UNLOCKED;
static char s_server[48], s_client[24];
static volatile int s_volume = -1;  // latest knob volume waiting to be sent
static volatile bool s_volume_queued;
static void (*s_recal_cb)(void);

void track_keys_on_recal(void (*cb)(void)) { s_recal_cb = cb; }

void track_keys_send_volume(int percent) {
  s_volume = percent;
  if (!s_queue || s_volume_queued) return;  // the queued request will pick up the newest value
  key_action_t act = ACT_VOLUME;
  s_volume_queued = xQueueSend(s_queue, &act, 0) == pdTRUE;
}

void track_keys_set_server(const char *ip, const char *client_id) {
  taskENTER_CRITICAL(&s_lock);
  strlcpy(s_server, ip, sizeof s_server);
  strlcpy(s_client, client_id, sizeof s_client);
  taskEXIT_CRITICAL(&s_lock);
}

static int rpc_open(const char *server) {
  struct sockaddr_in addr = {.sin_family = AF_INET, .sin_port = htons(RPC_PORT)};
  if (inet_pton(AF_INET, server, &addr.sin_addr) != 1) return -1;
  int fd = socket(AF_INET, SOCK_STREAM, 0);
  if (fd < 0) return -1;
  struct timeval tv = {.tv_sec = RPC_TIMEOUT_S};
  setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
  setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);
  if (connect(fd, (struct sockaddr *)&addr, sizeof addr) != 0) {
    close(fd);
    return -1;
  }
  return fd;
}

// Send one request, return the parsed reply with the same id (skipping server notifications).
static cJSON *rpc_call(int fd, const char *req, int id, char *buf) {
  if (send(fd, req, strlen(req), 0) < 0) return NULL;
  size_t have = 0;
  for (;;) {
    char *nl;
    while ((nl = memchr(buf, '\n', have)) != NULL) {
      *nl = '\0';
      cJSON *msg = cJSON_Parse(buf);
      size_t used = nl + 1 - buf;
      memmove(buf, nl + 1, have - used);
      have -= used;
      cJSON *mid = cJSON_GetObjectItem(msg, "id");
      if (cJSON_IsNumber(mid) && mid->valueint == id) return msg;
      cJSON_Delete(msg);
    }
    if (have >= RESP_MAX - 1) return NULL;
    int n = recv(fd, buf + have, RESP_MAX - 1 - have, 0);
    if (n <= 0) return NULL;
    have += n;
  }
}

// Find this client's group stream and its volume in a Server.GetStatus reply.
static bool find_client(cJSON *status, const char *client, const char **stream, int *percent, bool *muted) {
  cJSON *groups = cJSON_GetObjectItem(cJSON_GetObjectItem(cJSON_GetObjectItem(status, "result"), "server"), "groups");
  cJSON *g, *c;
  cJSON_ArrayForEach(g, groups) {
    cJSON_ArrayForEach(c, cJSON_GetObjectItem(g, "clients")) {
      if (strcmp(cJSON_GetStringValue(cJSON_GetObjectItem(c, "id")) ?: "", client) != 0) continue;
      cJSON *vol = cJSON_GetObjectItem(cJSON_GetObjectItem(c, "config"), "volume");
      *stream = cJSON_GetStringValue(cJSON_GetObjectItem(g, "stream_id"));
      *percent = cJSON_GetObjectItem(vol, "percent") ? cJSON_GetObjectItem(vol, "percent")->valueint : 100;
      *muted = cJSON_IsTrue(cJSON_GetObjectItem(vol, "muted"));
      return *stream != NULL;
    }
  }
  return false;
}

static void handle(key_action_t act) {
  if (act == ACT_VOLUME) s_volume_queued = false;  // newer knob values queue a fresh request from here on
  char server[sizeof s_server], client[sizeof s_client], req[256];
  taskENTER_CRITICAL(&s_lock);
  memcpy(server, s_server, sizeof server);
  memcpy(client, s_client, sizeof client);
  taskEXIT_CRITICAL(&s_lock);
  if (!server[0]) {
    ESP_LOGW(TAG, "key ignored: not connected to snapserver yet");
    return;
  }
  int fd = rpc_open(server);
  char *buf = malloc(RESP_MAX);
  cJSON *status = NULL, *reply = NULL;
  if (fd < 0 || !buf) {
    ESP_LOGW(TAG, "cannot reach %s:%d", server, RPC_PORT);
    goto out;
  }
  status = rpc_call(fd, "{\"id\":1,\"jsonrpc\":\"2.0\",\"method\":\"Server.GetStatus\"}\r\n", 1, buf);
  const char *stream;
  int percent;
  bool muted;
  if (!status || !find_client(status, client, &stream, &percent, &muted)) {
    ESP_LOGW(TAG, "client %s not found in server status", client);
    goto out;
  }
  const char *cmd = act == ACT_PREV ? "previous" : act == ACT_NEXT ? "next" : "playPause";
  int n = act == ACT_MUTE     ? keys_build_set_volume(req, sizeof req, 2, client, percent, !muted)
          : act == ACT_VOLUME ? keys_build_set_volume(req, sizeof req, 2, client, s_volume, muted)
                              : keys_build_stream_control(req, sizeof req, 2, stream, cmd);
  if (n < 0) goto out;
  reply = rpc_call(fd, req, 2, buf);
  cJSON *err = cJSON_GetObjectItem(reply, "error");
  if (!reply || err) {
    ESP_LOGW(TAG, "%s failed: %s", act == ACT_MUTE ? "mute" : act == ACT_VOLUME ? "volume" : cmd,
             err ? cJSON_GetStringValue(cJSON_GetObjectItem(err, "message")) ?: "error" : "no reply");
  } else if (act == ACT_MUTE) {
    ESP_LOGI(TAG, "%s", muted ? "unmuted" : "muted");
  } else if (act == ACT_VOLUME) {
    ESP_LOGI(TAG, "knob volume %d", s_volume);
  } else {
    ESP_LOGI(TAG, "%s on stream %s", cmd, stream);
  }
out:
  cJSON_Delete(reply);
  cJSON_Delete(status);
  free(buf);
  if (fd >= 0) close(fd);
}

static void worker_task(void *arg) {
  key_action_t act;
  for (;;)
    if (xQueueReceive(s_queue, &act, portMAX_DELAY)) handle(act);
}

static void poll_task(void *arg) {
#if CONFIG_TRACK_KEYS_SINGLE
  keys_single_t st;
  keys_single_init(&st, CONFIG_TRACK_KEYS_MUTE_HOLD_MS);
#else
  keys_state_t st;
  keys_init(&st, CONFIG_TRACK_KEYS_MUTE_HOLD_MS);
  bool pressed[KEY_COUNT];
#endif
  for (;;) {
    uint32_t now = (uint32_t)(esp_timer_get_time() / 1000);
#if CONFIG_TRACK_KEYS_SINGLE
    key_action_t act = keys_single_update(&st, gpio_get_level(GPIO[0]) == 0, now);
#else
    for (int k = 0; k < KEY_COUNT; k++) pressed[k] = gpio_get_level(GPIO[k]) == 0;
    key_action_t act = keys_update(&st, pressed, now);
#endif
    if (act == ACT_RECAL) {
      if (s_recal_cb) s_recal_cb();
    } else if (act != ACT_NONE) {
      status_led_flash();
      if (xQueueSend(s_queue, &act, 0) != pdTRUE) ESP_LOGW(TAG, "key dropped: previous one still running");
    }
    vTaskDelay(pdMS_TO_TICKS(POLL_MS));
  }
}

void track_keys_init(void) {
  gpio_config_t io = {.mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE};
  for (size_t k = 0; k < GPIO_N; k++) io.pin_bit_mask |= 1ULL << GPIO[k];
  gpio_config(&io);
  s_queue = xQueueCreate(2, sizeof(key_action_t));
  xTaskCreate(poll_task, "keys_poll", 2048, NULL, 5, NULL);
  xTaskCreate(worker_task, "keys_rpc", 6144, NULL, 4, NULL);
#if CONFIG_TRACK_KEYS_SINGLE
  ESP_LOGI(TAG, "single key on GPIO %d (1 tap play/pause, 2 next, 3 previous)", GPIO[0]);
#else
  ESP_LOGI(TAG, "on GPIO prev %d play %d next %d", GPIO[KEY_PREV], GPIO[KEY_PLAY], GPIO[KEY_NEXT]);
#endif
}

#else

void track_keys_init(void) {}
void track_keys_set_server(const char *ip, const char *client_id) {}
void track_keys_send_volume(int percent) {}
void track_keys_on_recal(void (*cb)(void)) {}

#endif
