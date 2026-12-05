-- Catálogo de Milos aprovado na issue #90. Diárias em reais, a R$ 6,00 por €.

-- Sai o catálogo da 0004, como no seu down. Uma reserva numa acomodação antiga
-- faz a migration falhar (RESTRICT): reserva nunca é apagada.
DELETE FROM acomodacoes
WHERE numero IN ('101', '102', '103', '104', '201', '202', '203', '204', '301', '302');

-- As amenidades saem junto, por cascata.
DELETE FROM tipos_acomodacao WHERE codigo IN ('duna', 'mare', 'terraco');

INSERT INTO tipos_acomodacao (codigo, nome, descricao, capacidade, diaria_catalogo, foto_url) VALUES
('suite-falesia', 'Suíte Falésia', '60 m² na falésia, com terraço de 25 m² voltado para o poente. A cama fica de frente para o vidro e o mar; atrás dela, o closet e o banho, com chuveiro de teto e banheira junto da janela. Paredes de cal, piso de pedra de Milos e carvalho claro. Berço sob pedido. Quatro delas são adaptadas, com rota sem degraus pelo funicular.', 2, 8700.00, '/photos/suite-cliff.webp'),
('suite-falesia-piscina', 'Suíte Falésia com Piscina', '70 m² e terraço de 45 m² com piscina de imersão aquecida de 8 m², desencontrada das vizinhas por muros de pedra e alecrim. Mesma planta da Suíte Falésia, com estar junto ao vidro. Só para adultos.', 2, 11700.00, '/photos/suite-cliff-pool.webp'),
('villa-enseada', 'Villa Enseada', '160 m² com um quarto, sala e banho com vista, e um deck de 80 m² com piscina infinita de 25 m² sobre a enseada. Daybed, mesa para quatro e o pôr do sol de frente.', 3, 20400.00, '/photos/villa-cove.webp'),
('pavilhao-praia', 'Pavilhão da Praia', 'Os dois únicos quartos na areia. 180 m² com jardim e deck que dão direto na enseada, piscina privativa e sala aberta para o mar.', 2, 28800.00, '/photos/beach-pavilion.webp'),
('villa-familia', 'Villa Família', '240 m² em dois volumes, com dois quartos (cada um com banho), sala, copa e 120 m² de área externa com piscina de 35 m² e jardim de plantas nativas.', 5, 31200.00, '/photos/villa-family.webp'),
('residencia-aegir', 'Residência Aegir', '520 m² com três suítes, sala, cozinha de chef e 400 m² de área externa com uma raia de 18 m ao longo da falésia e mesa para doze. Um anfitrião fica à disposição 24 horas.', 6, 72000.00, '/photos/residence-aegir.webp');

INSERT INTO amenidades_tipo (tipo_acomodacao_id, codigo, nome, descricao) VALUES
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'terraco', 'Terraço', 'Terraço de 25 m² com duas espreguiçadeiras de carvalho, voltado para o poente.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia'), 'berco', 'Berço', 'Berço montado no quarto, sob pedido.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'terraco', 'Terraço', 'Terraço de 45 m² com a piscina de imersão e espreguiçadeiras.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'suite-falesia-piscina'), 'piscina-privativa', 'Piscina privativa', 'Piscina de imersão aquecida de 8 m².'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'terraco', 'Terraço', 'Deck de 80 m² sobre a enseada, com daybed e mesa para quatro.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'piscina-privativa', 'Piscina privativa', 'Piscina infinita de 25 m².'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-enseada'), 'sala-de-estar', 'Sala de estar', 'Sala junto ao vidro, com sofás de linho.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'terraco', 'Terraço', 'Jardim e deck sobre a areia, com saída direta para a enseada.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'piscina-privativa', 'Piscina privativa', 'Piscina no jardim, junto da areia.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'sala-de-estar', 'Sala de estar', 'Sala junto ao vidro, com sofás de linho.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'pavilhao-praia'), 'acesso-a-enseada', 'Acesso à enseada', 'Saída direta do deck para a areia da enseada.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'terraco', 'Terraço', '120 m² de terraço e jardim de plantas nativas.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'berco', 'Berço', 'Berço montado no quarto, sob pedido.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'piscina-privativa', 'Piscina privativa', 'Piscina de 35 m².'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'sala-de-estar', 'Sala de estar', 'Sala junto ao vidro, com sofás de linho.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'villa-familia'), 'copa', 'Copa', 'Copa com geladeira, pia e mesa para seis.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'frigobar', 'Frigobar', 'Bebidas não alcoólicas e petiscos, repostos todo dia e incluídos na diária.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'chave-no-celular', 'Chave no celular', 'A porta abre pelo celular; há também um cartão.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'cenas-de-luz', 'Cenas de luz', 'Luz que acompanha o dia e um botão na cabeceira que desliga tudo.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'banheira-com-vista', 'Banheira com vista', 'Banheira junto do vidro, de frente para o mar.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'terraco', 'Terraço', '400 m² de terraços ao longo da falésia, com mesa para doze.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'piscina-privativa', 'Piscina privativa', 'Raia de 18 m.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'sala-de-estar', 'Sala de estar', 'Sala junto ao vidro, com sofás de linho.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'cozinha-de-chef', 'Cozinha de chef', 'Ilha de pedra e cozinha completa para o chef preparar o jantar na casa.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'residencia-aegir'), 'anfitriao-24h', 'Anfitrião 24h', 'Um anfitrião só da residência, a qualquer hora.');

-- Três dígitos; a centena é a categoria.
INSERT INTO acomodacoes (numero, tipo_acomodacao_id)
SELECT numero::text, tipo.id
FROM (VALUES
    ('suite-falesia', 101, 124),
    ('suite-falesia-piscina', 201, 216),
    ('villa-enseada', 301, 310),
    ('villa-familia', 401, 406),
    ('pavilhao-praia', 501, 502),
    ('residencia-aegir', 601, 602)
) AS faixa (codigo, primeiro, ultimo)
INNER JOIN tipos_acomodacao AS tipo ON faixa.codigo = tipo.codigo
CROSS JOIN LATERAL generate_series(faixa.primeiro, faixa.ultimo) AS numero
ORDER BY numero;
