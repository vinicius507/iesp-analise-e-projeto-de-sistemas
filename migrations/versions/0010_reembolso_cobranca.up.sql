ALTER TYPE status_cobranca ADD VALUE 'REEMBOLSADA';

ALTER TABLE cobrancas ADD COLUMN reembolsada_em timestamptz;

-- As text: PostgreSQL refuses a new enum value in the transaction that adds it.
ALTER TABLE cobrancas ADD CONSTRAINT ck_cobrancas_reembolsada CHECK (
    status::text <> 'REEMBOLSADA' OR reembolsada_em IS NOT NULL
);
