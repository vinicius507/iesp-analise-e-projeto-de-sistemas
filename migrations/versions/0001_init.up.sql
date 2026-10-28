CREATE TABLE usuarios (
    id uuid NOT NULL DEFAULT uuidv7(),
    nome varchar(125) NOT NULL,
    email varchar NOT NULL,
    senha_hash varchar NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_usuarios PRIMARY KEY (id)
);

CREATE UNIQUE INDEX uq_usuarios_email_normalizado ON usuarios (lower(email));
