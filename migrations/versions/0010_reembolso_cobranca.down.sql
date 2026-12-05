-- A refunded cobrança was paid before: it keeps paga_em, as ck_cobrancas_paga requires.
UPDATE cobrancas SET status = 'PAGA', atualizado_em = now()
WHERE status = 'REEMBOLSADA';

ALTER TABLE cobrancas DROP CONSTRAINT ck_cobrancas_reembolsada;

ALTER TABLE cobrancas DROP COLUMN reembolsada_em;

-- PostgreSQL does not remove a value from an enum: recreate the type.
ALTER TABLE cobrancas ALTER COLUMN status DROP DEFAULT;

ALTER TABLE cobrancas DROP CONSTRAINT ck_cobrancas_paga;

ALTER TYPE status_cobranca RENAME TO status_cobranca_antigo;

CREATE TYPE status_cobranca AS ENUM ('AGUARDANDO', 'PAGA', 'CANCELADA');

ALTER TABLE cobrancas
    ALTER COLUMN status TYPE status_cobranca USING status::text::status_cobranca;

ALTER TABLE cobrancas ALTER COLUMN status SET DEFAULT 'AGUARDANDO';

ALTER TABLE cobrancas ADD CONSTRAINT ck_cobrancas_paga CHECK (
    status <> 'PAGA' OR paga_em IS NOT NULL
);

DROP TYPE status_cobranca_antigo;
