ALTER TABLE tipos_acomodacao
    ADD COLUMN codigo varchar NOT NULL,
    ADD CONSTRAINT uq_tipos_acomodacao_codigo UNIQUE (codigo),
    ADD CONSTRAINT ck_tipos_acomodacao_codigo
        CHECK (codigo ~ '^[a-z0-9]+(-[a-z0-9]+)*$');
