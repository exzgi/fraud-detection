-- Müşteriler: modelin ihtiyaç duyduğu sabit profil bilgileri
CREATE TABLE customers (
    customer_id       VARCHAR(20) PRIMARY KEY,
    home_city         VARCHAR(50) NOT NULL,
    account_opened_on DATE        NOT NULL
);

-- İşlemler: hem geçmiş (import edilen) hem de canlı skorlanan işlemler
CREATE TABLE transactions (
    id                     BIGSERIAL PRIMARY KEY,
    transaction_id         VARCHAR(30)    NOT NULL UNIQUE,
    customer_id            VARCHAR(20)    NOT NULL REFERENCES customers (customer_id),
    occurred_at            TIMESTAMP      NOT NULL,
    amount                 NUMERIC(14, 2) NOT NULL CHECK (amount > 0),
    merchant_category      VARCHAR(30),
    transaction_type       VARCHAR(20)    NOT NULL,
    city                   VARCHAR(50)    NOT NULL,
    device_id              VARCHAR(40)    NOT NULL,
    source                 VARCHAR(10)    NOT NULL,          -- IMPORT: geçmiş veri, LIVE: canlı skorlanan

    -- Skorlama sırasında müşteri geçmişinden hesaplanan bağlam (açıklanabilirlik için saklanır)
    customer_avg_amount    NUMERIC(14, 2),
    is_new_device          BOOLEAN,
    seconds_since_last_tx  DOUBLE PRECISION,
    tx_count_last_1h       INTEGER,
    amount_sum_last_24h    NUMERIC(14, 2),

    -- Model sonucu
    fraud_score            DOUBLE PRECISION,
    suspicious             BOOLEAN,
    threshold              DOUBLE PRECISION,
    model_name             VARCHAR(50),
    scored_at              TIMESTAMP,

    -- SADECE SİMÜLASYON: Sentetik verideki gerçek etiket. Gerçek sistemde işlem anında bilinmez.
    actual_fraud           BOOLEAN
);

CREATE INDEX idx_tx_customer_time ON transactions (customer_id, occurred_at);
CREATE INDEX idx_tx_suspicious ON transactions (suspicious) WHERE suspicious;
CREATE INDEX idx_tx_scored_at ON transactions (scored_at);

-- Şüpheli işlemlerin sebepleri ("neden şüpheli?")
CREATE TABLE transaction_reasons (
    transaction_pk BIGINT           NOT NULL REFERENCES transactions (id) ON DELETE CASCADE,
    position       INTEGER          NOT NULL,
    feature        VARCHAR(50)      NOT NULL,
    effect         DOUBLE PRECISION NOT NULL,
    text           VARCHAR(300)     NOT NULL,
    PRIMARY KEY (transaction_pk, position)
);
