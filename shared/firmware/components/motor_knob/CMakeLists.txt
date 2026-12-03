idf_component_register(SRCS "motor_knob.c" "knob_logic.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_adc esp_driver_gpio esp_driver_ledc esp_timer nvs_flash track_keys)
