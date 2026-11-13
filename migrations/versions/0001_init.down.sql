DROP TABLE eventos_auditoria_reserva;

DROP TABLE eventos_auditoria;

DROP TABLE pagamentos_pix;

DROP TABLE cobrancas;

DROP TABLE reservas;

DROP FUNCTION registrar_evento_auditoria_reserva();

DROP TABLE acomodacoes;

DROP TABLE fotos_acomodacao;

DROP TABLE amenidades_tipo;

DROP TABLE tipos_acomodacao;

DROP TABLE recuperacoes_senha;

DROP TABLE usuarios;

DROP TYPE acao_evento_reserva;

DROP TYPE tipo_evento_auditoria;

DROP TYPE status_pagamento_pix;

DROP TYPE status_cobranca;

DROP TYPE status_reserva;

DROP TYPE perfil_usuario;

DROP EXTENSION btree_gist;
