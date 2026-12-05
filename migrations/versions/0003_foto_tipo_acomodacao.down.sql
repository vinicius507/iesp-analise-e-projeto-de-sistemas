CREATE TABLE fotos_acomodacao (
    id uuid NOT NULL DEFAULT uuidv7(),
    tipo_acomodacao_id uuid NOT NULL,
    url text NOT NULL,
    ordem int NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_fotos_acomodacao PRIMARY KEY (id),
    CONSTRAINT uq_fotos_acomodacao_ordem UNIQUE (tipo_acomodacao_id, ordem),
    CONSTRAINT ck_fotos_acomodacao_ordem CHECK (ordem >= 0),
    CONSTRAINT fk_fotos_acomodacao_tipo_acomodacao
        FOREIGN KEY (tipo_acomodacao_id)
        REFERENCES tipos_acomodacao(id) ON DELETE CASCADE
);

INSERT INTO fotos_acomodacao (tipo_acomodacao_id, url, ordem)
SELECT id, foto_url, 0 FROM tipos_acomodacao;

ALTER TABLE tipos_acomodacao DROP COLUMN foto_url;
