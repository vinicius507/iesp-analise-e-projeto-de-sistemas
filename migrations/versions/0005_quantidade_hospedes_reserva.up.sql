ALTER TABLE reservas ADD COLUMN quantidade_hospedes int NOT NULL;

ALTER TABLE reservas
    ADD CONSTRAINT ck_reservas_quantidade_hospedes CHECK (quantidade_hospedes > 0);
