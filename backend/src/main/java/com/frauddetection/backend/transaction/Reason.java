package com.frauddetection.backend.transaction;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;

/** Modelin bir işlemi şüpheli bulma sebeplerinden biri. */
@Embeddable
public class Reason {

    @Column(name = "feature", nullable = false)
    private String feature;

    @Column(name = "effect", nullable = false)
    private double effect;

    @Column(name = "text", nullable = false)
    private String text;

    protected Reason() {
    }

    public Reason(String feature, double effect, String text) {
        this.feature = feature;
        this.effect = effect;
        this.text = text;
    }

    public String getFeature() { return feature; }
    public double getEffect() { return effect; }
    public String getText() { return text; }
}
