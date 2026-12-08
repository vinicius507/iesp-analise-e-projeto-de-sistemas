CREATE TABLE alteracoes_email (
    id uuid NOT NULL DEFAULT uuidv7(),
    usuario_id uuid NOT NULL,
    novo_email varchar NOT NULL,
    token_hash text NOT NULL,
    expira_em timestamptz NOT NULL,
    utilizado_em timestamptz,
    criado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_alteracoes_email PRIMARY KEY (id),
    CONSTRAINT uq_alteracoes_email_token_hash UNIQUE (token_hash),
    CONSTRAINT fk_alteracoes_email_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios(id) ON DELETE CASCADE
);

CREATE INDEX ix_alteracoes_email_usuario_id ON alteracoes_email (usuario_id);
