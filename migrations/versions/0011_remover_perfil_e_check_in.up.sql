-- A recepcionista with reservas or eventos de auditoria fails the foreign keys.
DELETE FROM usuarios WHERE perfil = 'RECEPCIONISTA';

ALTER TABLE usuarios DROP COLUMN perfil;

DROP TYPE perfil_usuario;

ALTER TABLE reservas
    DROP CONSTRAINT ck_reservas_check_in_realizado,
    DROP CONSTRAINT ck_reservas_check_out_realizado,
    DROP COLUMN check_in_realizado_em,
    DROP COLUMN check_out_realizado_em;

-- A reserva or evento with a removed status fails the conversion.
-- PostgreSQL does not remove a value from an enum: recreate the type.
ALTER TYPE status_reserva RENAME TO status_reserva_antigo;

CREATE TYPE status_reserva AS ENUM (
    'PENDENTE',
    'CONFIRMADA',
    'CANCELADA'
);

-- The default, the exclusion constraint and the trigger depend on the column.
ALTER TABLE reservas
    ALTER COLUMN status DROP DEFAULT,
    DROP CONSTRAINT ex_reservas_periodo_acomodacao;

DROP TRIGGER tg_reservas_auditoria_status ON reservas;

ALTER TABLE reservas
    ALTER COLUMN status TYPE status_reserva USING status::text::status_reserva;

ALTER TABLE reservas
    ALTER COLUMN status SET DEFAULT 'PENDENTE',
    ADD CONSTRAINT ex_reservas_periodo_acomodacao EXCLUDE USING gist (
        acomodacao_id WITH =,
        daterange(data_check_in, data_check_out, '[)') WITH &&
    ) WHERE (status <> 'CANCELADA');

CREATE TRIGGER tg_reservas_auditoria_status
AFTER UPDATE OF status ON reservas
FOR EACH ROW
WHEN (OLD.status IS DISTINCT FROM NEW.status)
EXECUTE FUNCTION registrar_evento_auditoria_reserva();

DROP TYPE status_reserva_antigo;

ALTER TYPE acao_evento_reserva RENAME TO acao_evento_reserva_antigo;

CREATE TYPE acao_evento_reserva AS ENUM (
    'CRIADA',
    'CONFIRMADA',
    'CANCELADA'
);

ALTER TABLE eventos_auditoria_reserva
    ALTER COLUMN acao TYPE acao_evento_reserva USING acao::text::acao_evento_reserva;

DROP TYPE acao_evento_reserva_antigo;
