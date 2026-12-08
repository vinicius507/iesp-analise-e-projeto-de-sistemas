-- Falha quando uma conta excluída e uma conta nova têm o mesmo e-mail (ADR 0028).
-- Reativa as contas excluídas: a recuperação de senha volta a valer para elas.
DROP INDEX uq_usuarios_email_normalizado;
CREATE UNIQUE INDEX uq_usuarios_email_normalizado ON usuarios (lower(email));

ALTER TABLE usuarios DROP COLUMN excluido_em;
