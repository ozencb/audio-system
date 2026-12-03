idf_component_register(SRCS "track_keys.c" "keys_logic.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_driver_gpio esp_timer json lwip status_led)
