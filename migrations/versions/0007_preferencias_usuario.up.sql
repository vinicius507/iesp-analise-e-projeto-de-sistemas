-- Uma linha por usuário. Cada coluna nula segue o aparelho; os valores são os
-- códigos das opções do site.
CREATE TABLE preferencias (
    usuario_id uuid NOT NULL,
    tema varchar,
    cursor varchar,
    cor_cursor varchar,
    efeito_toque varchar,
    cor_toque varchar,
    foco varchar,
    cor_foco varchar,
    fonte varchar,
    tamanho_texto varchar,
    alto_contraste boolean,
    foco_reforcado boolean,
    rodape varchar,
    formato_fotos varchar,
    criado_em timestamptz NOT NULL DEFAULT now(),
    atualizado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT pk_preferencias PRIMARY KEY (usuario_id),
    CONSTRAINT ck_preferencias_tema CHECK (tema IN ('light', 'dark')),
    CONSTRAINT ck_preferencias_cursor CHECK (
        cursor IN ('system', 'circle', 'ring', 'dot', 'ring-dot', 'crosshair', 'diamond', 'trail')
    ),
    CONSTRAINT ck_preferencias_cor_cursor CHECK (cor_cursor IN ('ink', 'moss', 'sea')),
    CONSTRAINT ck_preferencias_efeito_toque CHECK (
        efeito_toque IN ('none', 'wave', 'ring', 'dot', 'spark')
    ),
    CONSTRAINT ck_preferencias_cor_toque CHECK (cor_toque IN ('ink', 'moss', 'sea')),
    CONSTRAINT ck_preferencias_foco CHECK (foco IN ('frame', 'thick', 'glow', 'fill')),
    CONSTRAINT ck_preferencias_cor_foco CHECK (cor_foco IN ('ink', 'moss', 'sea')),
    CONSTRAINT ck_preferencias_fonte CHECK (fonte IN ('classic', 'elegant', 'modern', 'easy')),
    CONSTRAINT ck_preferencias_tamanho_texto CHECK (
        tamanho_texto IN ('normal', 'large', 'larger')
    ),
    CONSTRAINT ck_preferencias_rodape CHECK (rodape IN ('simple', 'fragments', 'shell')),
    CONSTRAINT ck_preferencias_formato_fotos CHECK (
        formato_fotos IN ('rounded', 'square', 'arch', 'fragment')
    ),
    CONSTRAINT fk_preferencias_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES usuarios(id) ON DELETE CASCADE
);
