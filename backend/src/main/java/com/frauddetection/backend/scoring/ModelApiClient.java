package com.frauddetection.backend.scoring;

import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.time.Duration;

/** Python (FastAPI) model servisine HTTP isteği gönderen istemci. */
@Component
public class ModelApiClient {

    private final RestClient client;

    public ModelApiClient(RestClient.Builder builder, ModelApiProperties props) {
        var requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofSeconds(props.timeoutSeconds()));
        requestFactory.setReadTimeout(Duration.ofSeconds(props.timeoutSeconds()));
        this.client = builder.baseUrl(props.baseUrl()).requestFactory(requestFactory).build();
    }

    public ModelResponse predict(ModelRequest request) {
        try {
            return client.post().uri("/predict").body(request).retrieve().body(ModelResponse.class);
        } catch (RestClientException e) {
            throw new ModelApiException("Model API'sine ulaşılamadı veya hata döndü: " + e.getMessage(), e);
        }
    }
}
