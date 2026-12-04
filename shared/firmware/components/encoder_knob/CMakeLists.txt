idf_component_register(SRCS "encoder_knob.c" "enc_logic.c"
                       INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_driver_pcnt esp_driver_gpio esp_timer track_keys)
