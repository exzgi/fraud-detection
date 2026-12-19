package com.frauddetection.backend;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;
import org.springframework.data.web.config.EnableSpringDataWebSupport;

import static org.springframework.data.web.config.EnableSpringDataWebSupport.PageSerializationMode.VIA_DTO;

/**
 * Dolandırıcılık tespit backend'i — EĞİTİM AMAÇLI PROTOTİP.
 *
 * İşlemleri alır, müşteri geçmişinden davranışsal bağlamı hesaplar, Python model
 * API'sine skorlatır ve sonucu PostgreSQL'e kaydeder.
 */
@SpringBootApplication
@ConfigurationPropertiesScan
@EnableSpringDataWebSupport(pageSerializationMode = VIA_DTO)
public class FraudBackendApplication {

    public static void main(String[] args) {
        SpringApplication.run(FraudBackendApplication.class, args);
    }
}
