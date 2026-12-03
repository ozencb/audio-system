idf_component_register(SRCS "status_led.c" "led_logic.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_driver_ledc esp_event esp_wifi esp_netif esp_timer)
