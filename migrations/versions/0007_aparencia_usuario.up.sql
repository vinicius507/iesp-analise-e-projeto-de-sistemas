CREATE TYPE tipo_imagem_aparencia AS ENUM ('FOTO_PERFIL', 'CAPA');

CREATE TABLE imagens_prontas (
    tipo tipo_imagem_aparencia NOT NULL,
    codigo varchar NOT NULL,
    CONSTRAINT pk_imagens_prontas PRIMARY KEY (tipo, codigo),
    CONSTRAINT ck_imagens_prontas_codigo CHECK (codigo ~ '^[a-z0-9]+(-[a-z0-9]+)*$')
);

CREATE TABLE aparencias (
    usuario_id uuid NOT NULL,
    frase varchar(80),
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_aparencias PRIMARY KEY (usuario_id),
    CONSTRAINT ck_aparencias_frase CHECK (frase <> ''),
    CONSTRAINT fk_aparencias_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios(id) ON DELETE CASCADE
);

-- Uma linha por usuário e tipo: a escolha é uma imagem pronta ou uma imagem
-- enviada, nunca as duas. Sem linha, vale o padrão do site.
CREATE TABLE imagens_aparencia (
    usuario_id uuid NOT NULL,
    tipo tipo_imagem_aparencia NOT NULL,
    imagem_pronta_codigo varchar,
    conteudo bytea,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_imagens_aparencia PRIMARY KEY (usuario_id, tipo),
    CONSTRAINT ck_imagens_aparencia_origem
        CHECK (num_nonnulls(imagem_pronta_codigo, conteudo) = 1),
    CONSTRAINT ck_imagens_aparencia_tamanho CHECK (
        octet_length(conteudo) <= CASE tipo WHEN 'FOTO_PERFIL' THEN 102400 ELSE 307200 END
    ),
    CONSTRAINT fk_imagens_aparencia_aparencia
        FOREIGN KEY (usuario_id)
        REFERENCES aparencias(usuario_id) ON DELETE CASCADE,
    -- O tipo entra na FK: uma capa pronta não serve de foto de perfil.
    CONSTRAINT fk_imagens_aparencia_imagem_pronta
        FOREIGN KEY (tipo, imagem_pronta_codigo)
        REFERENCES imagens_prontas(tipo, codigo)
);
