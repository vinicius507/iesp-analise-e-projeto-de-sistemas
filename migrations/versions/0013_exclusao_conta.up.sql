ALTER TABLE usuarios ADD COLUMN excluido_em timestamptz;

-- A conta excluída mantém o e-mail, e o mesmo e-mail pode se cadastrar de novo.
DROP INDEX uq_usuarios_email_normalizado;
CREATE UNIQUE INDEX uq_usuarios_email_normalizado ON usuarios (lower(email))
    WHERE excluido_em IS NULL;
