-- As acomodações saem antes, porque bloqueiam a exclusão do tipo. Uma reserva
-- numa delas faz o downgrade falhar (RESTRICT): reserva nunca é apagada.
DELETE FROM acomodacoes
WHERE numero IN (
    SELECT numero::text
    FROM (VALUES
        (101, 124),
        (201, 216),
        (301, 310),
        (401, 406),
        (501, 502),
        (601, 602)
    ) AS faixa (primeiro, ultimo)
    CROSS JOIN LATERAL generate_series(faixa.primeiro, faixa.ultimo) AS numero
);

-- As amenidades saem junto, por cascata.
DELETE FROM tipos_acomodacao
WHERE codigo IN (
    'suite-falesia',
    'suite-falesia-piscina',
    'villa-enseada',
    'pavilhao-praia',
    'villa-familia',
    'residencia-aegir'
);

-- Volta o catálogo da 0004: cópia literal de 0004_catalogo_inicial.up.sql.

-- Catálogo aprovado na issue #80.

INSERT INTO tipos_acomodacao (codigo, nome, descricao, capacidade, diaria_catalogo, foto_url) VALUES
('duna', 'Suíte Duna', 'O quarto de casal clássico, no bloco central. Atrás da cama king, uma cabeceira de 35 ripas de cumaru; dos lados, criados-mudos com abajur de cerâmica. O banheiro fica num canto, com bancada de travertino, cuba de cerâmica e box de vidro. Há um armário de três portas, uma escrivaninha com cadeira de couro e uma poltrona de bouclé. A porta de vidro, com cortina de linho e voal, abre para uma varanda com duas cadeiras de rattan e guarda-corpo de cobogó.', 2, 1280.00, '/photos/suite-dune.webp'),
('mare', 'Suíte Maré', 'A suíte grande das alas. A cama king fica de frente para a varanda, com uma parede de ripas atrás; por trás dela está o banheiro, com bancada dupla, dois espelhos redondos e um chuveiro separado por cobogó. Ao lado da janela, uma banheira de imersão recebe a luz em bolinhas da tela de cobogó. A sala tem sofá de linho, duas poltronas, mesa redonda e um aparador-bar de travertino. O armário tem portas de palhinha. Na varanda, uma cama de dossel com voal e duas cadeiras.', 3, 2150.00, '/photos/suite-tide.webp'),
('terraco', 'Suíte Terraço', 'Fica no telhado de um dos degraus da ala, então o quarto tem um terraço só seu. Dentro, um painel ripado de madeira atrás da cama king, dois criados-mudos com pendentes, uma poltrona de vime e um vidro de 7 metros com voal. Lá fora, 55 m² de deck com uma piscina privativa de pedra escura, uma pérgola de madeira sobre duas espreguiçadeiras e floreiras com plantas pendentes nos três lados. É a suíte do pôr do sol.', 5, 3600.00, '/photos/suite-terrace.webp');

INSERT INTO amenidades_tipo (tipo_acomodacao_id, codigo, nome, descricao) VALUES
((SELECT id FROM tipos_acomodacao WHERE codigo = 'duna'), 'wi-fi', 'Wi-Fi', 'Internet sem fio no quarto e nas áreas comuns do hotel.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'duna'), 'ar-condicionado', 'Ar-condicionado', 'Ar-condicionado com controle individual de temperatura.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'duna'), 'frigobar', 'Frigobar', 'Frigobar com bebidas e petiscos.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'duna'), 'cofre', 'Cofre', 'Cofre eletrônico no armário.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'duna'), 'varanda', 'Varanda', 'Varanda de 6 m² com duas cadeiras de rattan e guarda-corpo de cobogó.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'wi-fi', 'Wi-Fi', 'Internet sem fio no quarto e nas áreas comuns do hotel.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'ar-condicionado', 'Ar-condicionado', 'Ar-condicionado com controle individual de temperatura.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'frigobar', 'Frigobar', 'Frigobar com bebidas e petiscos, no aparador-bar de travertino da sala.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'cofre', 'Cofre', 'Cofre eletrônico no armário de palhinha.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'varanda', 'Varanda', 'Varanda de 15 m² com cama de dossel de voal e duas cadeiras.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'banheira-imersao', 'Banheira de imersão', 'Banheira de imersão junto da janela, com a luz filtrada pela tela de cobogó.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'mare'), 'sala-de-estar', 'Sala de estar', 'Sala com sofá de linho, duas poltronas e mesa redonda.'),

((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'wi-fi', 'Wi-Fi', 'Internet sem fio no quarto e nas áreas comuns do hotel.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'ar-condicionado', 'Ar-condicionado', 'Ar-condicionado com controle individual de temperatura.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'frigobar', 'Frigobar', 'Frigobar com bebidas e petiscos.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'cofre', 'Cofre', 'Cofre eletrônico no armário.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'terraco-privativo', 'Terraço privativo', 'Deck de 55 m² com pérgola de madeira, duas espreguiçadeiras e floreiras nos três lados.'),
((SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'), 'piscina-privativa', 'Piscina privativa', 'Piscina de pedra escura de 2,6 × 5 m no terraço.');

INSERT INTO acomodacoes (numero, tipo_acomodacao_id) VALUES
('201', (SELECT id FROM tipos_acomodacao WHERE codigo = 'duna')),
('202', (SELECT id FROM tipos_acomodacao WHERE codigo = 'duna')),
('203', (SELECT id FROM tipos_acomodacao WHERE codigo = 'duna')),
('204', (SELECT id FROM tipos_acomodacao WHERE codigo = 'duna')),
('101', (SELECT id FROM tipos_acomodacao WHERE codigo = 'mare')),
('102', (SELECT id FROM tipos_acomodacao WHERE codigo = 'mare')),
('103', (SELECT id FROM tipos_acomodacao WHERE codigo = 'mare')),
('104', (SELECT id FROM tipos_acomodacao WHERE codigo = 'mare')),
('301', (SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco')),
('302', (SELECT id FROM tipos_acomodacao WHERE codigo = 'terraco'));
