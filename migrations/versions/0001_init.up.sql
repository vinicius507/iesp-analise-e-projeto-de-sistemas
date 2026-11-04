CREATE EXTENSION btree_gist;

CREATE TYPE perfil_usuario AS ENUM ('CLIENTE', 'RECEPCIONISTA');

CREATE TYPE status_reserva AS ENUM (
    'PENDENTE',
    'CONFIRMADA',
    'CANCELADA',
    'CHECK_IN_REALIZADO',
    'CHECK_OUT_REALIZADO'
);

CREATE TYPE status_pagamento AS ENUM ('AGUARDANDO', 'CONFIRMADO', 'CANCELADO');

CREATE TYPE status_cobranca_pix AS ENUM ('ATIVA', 'PAGA', 'EXPIRADA', 'CANCELADA');

CREATE TYPE tipo_evento_auditoria AS ENUM ('RESERVA');

CREATE TYPE acao_evento_reserva AS ENUM (
    'CRIADA',
    'CONFIRMADA',
    'CANCELADA',
    'CHECK_IN_REALIZADO',
    'CHECK_OUT_REALIZADO'
);

CREATE TABLE usuarios (
    id uuid NOT NULL DEFAULT uuidv7(),
    nome varchar(125) NOT NULL,
    email varchar NOT NULL,
    senha_hash text NOT NULL,
    perfil perfil_usuario NOT NULL DEFAULT 'CLIENTE',
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_usuarios PRIMARY KEY (id)
);

CREATE UNIQUE INDEX uq_usuarios_email_normalizado ON usuarios (lower(email));

CREATE TABLE recuperacoes_senha (
    id uuid NOT NULL DEFAULT uuidv7(),
    usuario_id uuid NOT NULL,
    token_hash text NOT NULL,
    expira_em timestamptz NOT NULL,
    utilizado_em timestamptz,
    CONSTRAINT pk_recuperacoes_senha PRIMARY KEY (id),
    CONSTRAINT uq_recuperacoes_senha_token_hash UNIQUE (token_hash),
    CONSTRAINT fk_recuperacoes_senha_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios(id) ON DELETE CASCADE
);

CREATE INDEX ix_recuperacoes_senha_usuario_id ON recuperacoes_senha (usuario_id);

CREATE TABLE tipos_acomodacao (
    id uuid NOT NULL DEFAULT uuidv7(),
    nome varchar NOT NULL,
    descricao text NOT NULL,
    capacidade int NOT NULL,
    diaria_catalogo numeric(12, 2) NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_tipos_acomodacao PRIMARY KEY (id),
    CONSTRAINT uq_tipos_acomodacao_nome UNIQUE (nome),
    CONSTRAINT ck_tipos_acomodacao_capacidade CHECK (capacidade > 0),
    CONSTRAINT ck_tipos_acomodacao_diaria_catalogo CHECK (diaria_catalogo > 0)
);

CREATE TABLE amenidades_tipo (
    id uuid NOT NULL DEFAULT uuidv7(),
    tipo_acomodacao_id uuid NOT NULL,
    codigo varchar NOT NULL,
    nome varchar NOT NULL,
    descricao text NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_amenidades_tipo PRIMARY KEY (id),
    CONSTRAINT uq_amenidades_tipo_codigo UNIQUE (tipo_acomodacao_id, codigo),
    CONSTRAINT fk_amenidades_tipo_tipo_acomodacao
        FOREIGN KEY (tipo_acomodacao_id)
        REFERENCES tipos_acomodacao(id) ON DELETE CASCADE
);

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

CREATE TABLE acomodacoes (
    id uuid NOT NULL DEFAULT uuidv7(),
    numero varchar NOT NULL,
    tipo_acomodacao_id uuid NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_acomodacoes PRIMARY KEY (id),
    CONSTRAINT uq_acomodacoes_numero UNIQUE (numero),
    CONSTRAINT fk_acomodacoes_tipo_acomodacao
        FOREIGN KEY (tipo_acomodacao_id)
        REFERENCES tipos_acomodacao(id) ON DELETE RESTRICT
);

CREATE INDEX ix_acomodacoes_tipo_acomodacao_id ON acomodacoes (tipo_acomodacao_id);

CREATE TABLE reservas (
    id uuid NOT NULL DEFAULT uuidv7(),
    cliente_id uuid NOT NULL,
    acomodacao_id uuid NOT NULL,
    data_check_in date NOT NULL,
    data_check_out date NOT NULL,
    diaria_contratada numeric(12, 2) NOT NULL,
    status status_reserva NOT NULL DEFAULT 'PENDENTE',
    check_in_realizado_em timestamptz,
    check_out_realizado_em timestamptz,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_reservas PRIMARY KEY (id),
    CONSTRAINT fk_reservas_cliente
        FOREIGN KEY (cliente_id)
        REFERENCES usuarios(id) ON DELETE RESTRICT,
    CONSTRAINT fk_reservas_acomodacao
        FOREIGN KEY (acomodacao_id)
        REFERENCES acomodacoes(id) ON DELETE RESTRICT,
    CONSTRAINT ck_reservas_periodo CHECK (data_check_out > data_check_in),
    CONSTRAINT ck_reservas_diaria_contratada CHECK (diaria_contratada > 0),
    CONSTRAINT ck_reservas_check_in_realizado CHECK (
        status <> 'CHECK_IN_REALIZADO' OR check_in_realizado_em IS NOT NULL
    ),
    CONSTRAINT ck_reservas_check_out_realizado CHECK (
        status <> 'CHECK_OUT_REALIZADO'
        OR (check_in_realizado_em IS NOT NULL AND check_out_realizado_em IS NOT NULL)
    ),
    CONSTRAINT ex_reservas_periodo_acomodacao EXCLUDE USING gist (
        acomodacao_id WITH =,
        daterange(data_check_in, data_check_out, '[)') WITH &&
    ) WHERE (status <> 'CANCELADA')
);

CREATE INDEX ix_reservas_cliente_id ON reservas (cliente_id);

CREATE INDEX ix_reservas_acomodacao_id ON reservas (acomodacao_id);

CREATE TABLE pagamentos (
    id uuid NOT NULL DEFAULT uuidv7(),
    reserva_id uuid NOT NULL,
    status status_pagamento NOT NULL DEFAULT 'AGUARDANDO',
    valor numeric(12, 2) NOT NULL,
    confirmado_em timestamptz,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_pagamentos PRIMARY KEY (id),
    CONSTRAINT uq_pagamentos_reserva_id UNIQUE (reserva_id),
    CONSTRAINT fk_pagamentos_reserva
        FOREIGN KEY (reserva_id)
        REFERENCES reservas(id) ON DELETE RESTRICT,
    CONSTRAINT ck_pagamentos_valor CHECK (valor > 0),
    CONSTRAINT ck_pagamentos_confirmado CHECK (
        status <> 'CONFIRMADO' OR confirmado_em IS NOT NULL
    )
);

CREATE TABLE cobrancas_pix (
    id uuid NOT NULL DEFAULT uuidv7(),
    pagamento_id uuid NOT NULL,
    txid varchar NOT NULL,
    codigo text NOT NULL,
    status status_cobranca_pix NOT NULL DEFAULT 'ATIVA',
    paga_em timestamptz,
    end_to_end_id varchar,
    expira_em timestamptz NOT NULL,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_cobrancas_pix PRIMARY KEY (id),
    CONSTRAINT uq_cobrancas_pix_txid UNIQUE (txid),
    CONSTRAINT uq_cobrancas_pix_end_to_end_id UNIQUE (end_to_end_id),
    CONSTRAINT fk_cobrancas_pix_pagamento
        FOREIGN KEY (pagamento_id)
        REFERENCES pagamentos(id) ON DELETE RESTRICT,
    CONSTRAINT ck_cobrancas_pix_paga CHECK (
        status <> 'PAGA' OR (paga_em IS NOT NULL AND end_to_end_id IS NOT NULL)
    )
);

CREATE INDEX ix_cobrancas_pix_pagamento_id ON cobrancas_pix (pagamento_id);

CREATE UNIQUE INDEX uq_cobrancas_pix_ativa_por_pagamento ON cobrancas_pix (pagamento_id)
WHERE status = 'ATIVA';

CREATE TABLE eventos_auditoria (
    id uuid NOT NULL DEFAULT uuidv7(),
    ator_usuario_id uuid,
    tipo_evento tipo_evento_auditoria NOT NULL,
    ocorrido_em timestamptz NOT NULL DEFAULT now(),
    correlacao_id uuid NOT NULL,
    CONSTRAINT pk_eventos_auditoria PRIMARY KEY (id),
    CONSTRAINT fk_eventos_auditoria_ator_usuario
        FOREIGN KEY (ator_usuario_id)
        REFERENCES usuarios(id) ON DELETE RESTRICT
);

CREATE INDEX ix_eventos_auditoria_ator_usuario_id ON eventos_auditoria (ator_usuario_id);

CREATE INDEX ix_eventos_auditoria_correlacao_id ON eventos_auditoria (correlacao_id);

CREATE TABLE eventos_auditoria_reserva (
    evento_auditoria_id uuid NOT NULL,
    reserva_id uuid NOT NULL,
    acao acao_evento_reserva NOT NULL,
    CONSTRAINT pk_eventos_auditoria_reserva PRIMARY KEY (evento_auditoria_id),
    CONSTRAINT fk_eventos_auditoria_reserva_evento_auditoria
        FOREIGN KEY (evento_auditoria_id)
        REFERENCES eventos_auditoria(id) ON DELETE RESTRICT,
    CONSTRAINT fk_eventos_auditoria_reserva_reserva
        FOREIGN KEY (reserva_id)
        REFERENCES reservas(id) ON DELETE RESTRICT
);

CREATE INDEX ix_eventos_auditoria_reserva_reserva_id ON eventos_auditoria_reserva (reserva_id);

-- See ADR 0017: the use case sets app.ator and app.correlacao_id in the transaction.
CREATE FUNCTION registrar_evento_auditoria_reserva() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    -- A parameter already used in the session reads back as an empty string, not NULL.
    ator text := NULLIF(current_setting('app.ator', true), '');
    correlacao text := NULLIF(current_setting('app.correlacao_id', true), '');
    evento_id uuid;
BEGIN
    IF ator IS NULL OR correlacao IS NULL THEN
        RAISE EXCEPTION 'Writing to reservas requires app.ator and app.correlacao_id in the transaction.';
    END IF;

    INSERT INTO eventos_auditoria (ator_usuario_id, tipo_evento, correlacao_id)
    VALUES (
        CASE WHEN ator = 'sistema' THEN NULL ELSE ator::uuid END,
        'RESERVA',
        correlacao::uuid
    )
    RETURNING id INTO evento_id;

    INSERT INTO eventos_auditoria_reserva (evento_auditoria_id, reserva_id, acao)
    VALUES (
        evento_id,
        NEW.id,
        (CASE WHEN TG_OP = 'INSERT' THEN 'CRIADA' ELSE NEW.status::text END)::acao_evento_reserva
    );

    RETURN NULL;
END;
$$;

CREATE TRIGGER tg_reservas_auditoria_criacao
AFTER INSERT ON reservas
FOR EACH ROW
EXECUTE FUNCTION registrar_evento_auditoria_reserva();

CREATE TRIGGER tg_reservas_auditoria_status
AFTER UPDATE OF status ON reservas
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION registrar_evento_auditoria_reserva();
